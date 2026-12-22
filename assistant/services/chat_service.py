import logging

from django.conf import settings
from .rate_limit_service import (

    reserve_ai_request,

    AIRateLimitError,

    AIServiceUnavailableError

)
from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)

from django.db import transaction

from django.utils import timezone

from groq import Groq, GroqError

from accounts.models import CustomUser

from assistant.models import (
    AIConversation,
    AIMessage,
)

from .prompt_service import build_system_prompt


logger = logging.getLogger(__name__)


ALLOWED_ROLES = {

    CustomUser.Role.FARMER,

    CustomUser.Role.BUYER,

    CustomUser.Role.SELLER,

}


# ==========================================
# CHECK USER PERMISSION
# ==========================================

def require_assistant_user(user):

    if (

        not user.is_authenticated

        or not user.is_active

        or user.role not in ALLOWED_ROLES

    ):

        raise PermissionDenied(
            "AI Assistant access is not permitted."
        )


# ==========================================
# GET USER CONVERSATIONS
# ==========================================

def get_user_conversations(user):

    require_assistant_user(user)

    return AIConversation.objects.filter(

        user=user

    ).order_by("-updated_at", "-pk")


# ==========================================
# GET OWNED CONVERSATION
# ==========================================

def get_owned_conversation(user, conversation_id):

    require_assistant_user(user)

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
# CREATE CONVERSATION
# ==========================================

def create_conversation(
    user,
    language=AIConversation.Language.AUTO
):

    require_assistant_user(user)

    if language not in AIConversation.Language.values:

        raise ValidationError(
            "Invalid language selection."
        )

    return AIConversation.objects.create(

        user=user,

        title="New Conversation",

        language=language

    )


# ==========================================
# VALIDATE USER MESSAGE
# ==========================================

def validate_user_message(content):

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

            f"Messages cannot exceed "
            f"{settings.GROQ_MAX_USER_MESSAGE_LENGTH} "
            f"characters."

        )

    return content


# ==========================================
# GENERATE GROQ RESPONSE
# ==========================================

def generate_ai_reply(
    user,
    conversation,
    history,
    question
):

    if not settings.GROQ_API_KEY:

        raise AIServiceUnavailableError(

            "AI Assistant is temporarily unavailable."

        )

    api_messages = [

        {

            "role": "system",

            "content": build_system_prompt(

                user,

                conversation.language

            )

        }

    ]

    for message in history:

        api_messages.append({

            "role": message.role,

            "content": message.content

        })

    api_messages.append({

        "role": "user",

        "content": question

    })

    try:

        client = Groq(

            api_key=settings.GROQ_API_KEY,

            timeout=settings.GROQ_TIMEOUT,

            max_retries=0

        )

        response = client.chat.completions.create(

            model=settings.GROQ_MODEL,

            messages=api_messages,

            max_completion_tokens=(
                settings.GROQ_MAX_COMPLETION_TOKENS
            )

        )

    except GroqError as error:

        logger.warning(

            "Groq API request failed. Type: %s, Status: %s",

            type(error).__name__,

            getattr(error, "status_code", None)

        )

        if getattr(error, "status_code", None) == 429:

            raise AIRateLimitError(

                "The AI Assistant is busy. "
                "Please try again after some time."

            ) from None

        raise AIServiceUnavailableError(

            "Unable to generate an AI response. "
            "Please try again later."

        ) from None
    if not response.choices:

        raise AIServiceUnavailableError(

            "The AI Assistant returned no response."

        )

    answer = response.choices[0].message.content

    if not isinstance(answer, str) or not answer.strip():

        raise AIServiceUnavailableError(

            "The AI Assistant returned an empty response."

        )

    return answer.strip()


# ==========================================
#  HISTORY OPTIMIZATION
# ==========================================
def limit_message_history(history):

    max_chars = max(

        0,

        getattr(
            settings,
            "GROQ_MAX_HISTORY_CHARS",
            16000
        )

    )

    selected_messages = []

    used_chars = 0

    for message in reversed(history):

        message_length = len(message.content)

        if used_chars + message_length > max_chars:

            break

        selected_messages.append(message)

        used_chars += message_length

    selected_messages.reverse()

    # Avoid starting the history with an assistant reply
    # whose preceding user question was removed.

    while (

        selected_messages

        and selected_messages[0].role
        == AIMessage.Role.ASSISTANT

    ):

        selected_messages.pop(0)

    return selected_messages
def send_message(user, conversation_id, content):

    conversation = get_owned_conversation(

        user,

        conversation_id

    )

    question = validate_user_message(content)

    original_updated_at = conversation.updated_at

    history = list(

        AIMessage.objects.filter(

            conversation=conversation

        ).order_by("-id")[

            :settings.GROQ_HISTORY_LIMIT

        ]

    )

    history.reverse()

    optimized_history = limit_message_history(
        history
    )

    reserve_ai_request(user)

    # Call Groq before opening a database transaction.

    answer = generate_ai_reply(

        user=user,

        conversation=conversation,

        history=optimized_history,

        question=question

    )

    title = conversation.title

    if not history and title == "New Conversation":

        title = " ".join(question.split())[:120]

    with transaction.atomic():

        # Prevent saving a response to a conversation
        # that was changed while the API request was running.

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

                "The conversation has changed. "
                "Please refresh and try again."

            )

        user_message = AIMessage.objects.create(

            conversation=conversation,

            role=AIMessage.Role.USER,

            content=question

        )

        assistant_message = AIMessage.objects.create(

            conversation=conversation,

            role=AIMessage.Role.ASSISTANT,

            content=answer

        )

    return user_message, assistant_message