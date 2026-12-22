import logging

from django.conf import settings

from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)

from django.db import transaction

from django.utils import timezone

from groq import Groq, GroqError

from accounts.models import CustomUser

from assistant.models import AIConversation, AIMessage

from .prompt_service import build_system_prompt


logger = logging.getLogger(__name__)


ALLOWED_ROLES = {

    CustomUser.Role.FARMER,

    CustomUser.Role.BUYER,

    CustomUser.Role.SELLER

}


# ==========================================
# USER PERMISSION
# ==========================================

def validate_assistant_user(user):

    if (

        not user.is_authenticated

        or not user.is_active

        or user.role not in ALLOWED_ROLES

    ):

        raise PermissionDenied(
            "AI Assistant access is not permitted."
        )


# ==========================================
# CREATE CONVERSATION
# ==========================================

def create_conversation(

    user,

    language=AIConversation.Language.AUTO

):

    validate_assistant_user(user)

    if language not in AIConversation.Language.values:

        raise ValidationError(
            "Invalid language selection."
        )

    return AIConversation.objects.create(

        user=user,

        language=language,

        title="New Conversation"

    )


# ==========================================
# GET USER CONVERSATIONS
# ==========================================

def get_user_conversations(user):

    validate_assistant_user(user)

    return AIConversation.objects.filter(

        user=user

    ).order_by(

        "-updated_at",

        "-pk"

    )


# ==========================================
# GET OWN CONVERSATION
# ==========================================

def get_owned_conversation(user, conversation_id):

    validate_assistant_user(user)

    conversation = AIConversation.objects.filter(

        pk=conversation_id,

        user=user

    ).first()

    if conversation is None:

        raise ValidationError(
            "Conversation not found."
        )

    return conversation


# ==========================================
# VALIDATE USER MESSAGE
# ==========================================

def validate_message(content):

    if not isinstance(content, str):

        raise ValidationError(
            "Invalid message."
        )

    content = content.strip()

    if not content:

        raise ValidationError(
            "Please enter a message."
        )

    if len(content) > settings.GROQ_MAX_USER_MESSAGE_LENGTH:

        raise ValidationError(

            f"Message cannot exceed "
            f"{settings.GROQ_MAX_USER_MESSAGE_LENGTH} characters."

        )

    return content


# ==========================================
# BUILD MESSAGE HISTORY
# ==========================================

def build_message_history(conversation):

    recent_messages = list(

        conversation.messages.order_by("-id")[

            :settings.GROQ_HISTORY_LIMIT

        ]

    )

    recent_messages.reverse()

    return [

        {

            "role": message.role,

            "content": message.content

        }

        for message in recent_messages

    ]


# ==========================================
# GROQ API CALL
# ==========================================

def generate_ai_reply(user, conversation, content):

    if not settings.GROQ_API_KEY:

        raise ValidationError(
            "AI Assistant is temporarily unavailable."
        )

    system_prompt = build_system_prompt(

        user,

        conversation.language

    )

    messages = [

        {

            "role": "system",

            "content": system_prompt

        }

    ]

    messages.extend(

        build_message_history(conversation)

    )

    messages.append({

        "role": "user",

        "content": content

    })

    try:

        client = Groq(

            api_key=settings.GROQ_API_KEY,

            timeout=settings.GROQ_TIMEOUT,

            max_retries=0

        )

        response = client.chat.completions.create(

            model=settings.GROQ_MODEL,

            messages=messages,

            max_completion_tokens=(
                settings.GROQ_MAX_COMPLETION_TOKENS
            )

        )

    except GroqError as error:

        logger.warning(

            "Groq API request failed: %s, status=%s",

            type(error).__name__,

            getattr(error, "status_code", None)

        )

        raise ValidationError(

            "AI Assistant is temporarily unavailable. "
            "Please try again later."

        ) from error

    if not response.choices:

        raise ValidationError(
            "The AI returned an empty response."
        )

    answer = response.choices[0].message.content

    if not answer or not answer.strip():

        raise ValidationError(
            "The AI could not generate a response. "
            "Please try again."
        )

    return answer.strip()


# ==========================================
# SEND AND SAVE MESSAGE
# ==========================================

def send_message(user, conversation_id, content):

    conversation = get_owned_conversation(

        user,

        conversation_id

    )

    content = validate_message(content)

    original_updated_at = conversation.updated_at

    title = conversation.title

    if (

        title == "New Conversation"

        and not conversation.messages.exists()

    ):

        title = " ".join(content.split())[:120]

    # Call Groq before opening the database transaction.

    answer = generate_ai_reply(

        user,

        conversation,

        content

    )

    # Save the question and answer together.

    with transaction.atomic():

        updated = AIConversation.objects.filter(

            pk=conversation.pk,

            user=user,

            updated_at=original_updated_at

        ).update(

            title=title,

            updated_at=timezone.now()

        )

        if not updated:

            raise ValidationError(

                "This conversation changed while the AI "
                "was responding. Please try again."

            )

        user_message = AIMessage.objects.create(

            conversation=conversation,

            role=AIMessage.Role.USER,

            content=content

        )

        assistant_message = AIMessage.objects.create(

            conversation=conversation,

            role=AIMessage.Role.ASSISTANT,

            content=answer

        )

    return user_message, assistant_message