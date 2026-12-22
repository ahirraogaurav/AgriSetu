from django.contrib import messages
from django.db.models import Exists, OuterRef, Q
from django.contrib.auth.decorators import login_required
from .services.formatting_service import (
    format_ai_response
)
from .services.rate_limit_service import (
    AIRateLimitError,
    AIServiceUnavailableError
)
from django.core.exceptions import ValidationError
from .services.rate_limit_service import AIRateLimitError
from django.core.paginator import Paginator

from django.http import JsonResponse

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.utils import timezone

from django.views.decorators.http import (
    require_GET,
    require_POST,
)

from community.services import get_community_layout

from .models import AIConversation, AIMessage

from .forms import (
    ConversationForm,
    AIMessageForm,
    RenameConversationForm,
)

from .services.chat_service import (
    require_assistant_user,
    get_user_conversations,
    create_conversation,
    send_message,
)


# ==========================================
# SHARED CHAT PAGE
# ==========================================

def render_chat_page(request, conversation=None):

    require_assistant_user(request.user)

    conversations = get_user_conversations(
        request.user
    )

    total_conversations = conversations.count()

    search_query = request.GET.get(

        "q",

        ""

    ).strip()[:100]


    # Search only the current user's conversations.

    if search_query:

        matching_messages = AIMessage.objects.filter(

            conversation_id=OuterRef("pk"),

            content__icontains=search_query

        )

        conversations = conversations.annotate(

            contains_search=Exists(matching_messages)

        ).filter(

            Q(title__icontains=search_query)

            |

            Q(contains_search=True)

        )


    conversation_page = Paginator(

        conversations,

        25

    ).get_page(

        request.GET.get("chats")

    )


    chat_messages = []

    message_page = None

    selected_language = AIConversation.Language.AUTO


    if conversation:

        message_page = Paginator(

            conversation.messages.order_by("-id"),

            50

        ).get_page(

            request.GET.get("messages")

        )

        chat_messages = list(

            reversed(message_page.object_list)

        )

        selected_language = conversation.language


    return render(

        request,

        "assistant/chat.html",

        {

            "layout_template":

                get_community_layout(request.user),

            "assistant_active": True,

            "conversation": conversation,

            "conversation_page": conversation_page,

            "chat_messages": chat_messages,

            "message_page": message_page,

            "search_query": search_query,

            "matching_conversations":

                conversation_page.paginator.count,

            "total_conversations": total_conversations,

            "create_form": ConversationForm(),

            "message_form": AIMessageForm(),

            "language_form": ConversationForm(

                initial={

                    "language": selected_language

                }

            ),

            "rename_form": RenameConversationForm(

                initial={

                    "title":

                        conversation.title

                        if conversation

                        else ""

                }

            ),

        }

    )


# ==========================================
# ASSISTANT HOME
# ==========================================

@login_required
@require_GET
def home(request):

    return render_chat_page(request)


# ==========================================
# OPEN CONVERSATION
# ==========================================

@login_required
@require_GET
def conversation_detail(request, pk):

    conversation = get_object_or_404(

        get_user_conversations(request.user),

        pk=pk

    )

    return render_chat_page(

        request,

        conversation=conversation

    )


# ==========================================
# CREATE CONVERSATION
# ==========================================

@login_required
@require_POST
def create_chat(request):

    require_assistant_user(request.user)

    form = ConversationForm(request.POST)

    if not form.is_valid():

        messages.error(

            request,

            "Please select a valid language."

        )

        return redirect("assistant:home")

    conversation = create_conversation(

        user=request.user,

        language=form.cleaned_data["language"]

    )

    return redirect(

        "assistant:conversation_detail",

        pk=conversation.pk

    )


# ==========================================
# SEND AI MESSAGE
# ==========================================

@login_required
@require_POST
def send_chat_message(request, pk):

    conversation = get_object_or_404(

        get_user_conversations(request.user),

        pk=pk

    )

    is_ajax = (

        request.headers.get("X-Requested-With")

        == "XMLHttpRequest"

    )

    form = AIMessageForm(request.POST)

    if not form.is_valid():

        error_message = (

            form.errors.get("content", [

                "Please enter a valid message."

            ])[0]

        )

        if is_ajax:

            return JsonResponse(

                {

                    "success": False,

                    "error": str(error_message)

                },

                status=400

            )

        messages.error(request, error_message)

        return redirect(

            "assistant:conversation_detail",

            pk=conversation.pk

        )

    try:

        user_message, assistant_message = send_message(

            user=request.user,

            conversation_id=conversation.pk,

            content=form.cleaned_data["content"]

        )

    except ValidationError as error:

        error_message = " ".join(error.messages)

        if isinstance(error, AIRateLimitError):

            response_status = 429

        elif isinstance(error, AIServiceUnavailableError):

            response_status = 503

        else:

            response_status = 400

        if is_ajax:

            return JsonResponse(

                {

                    "success": False,

                    "error": error_message

                },

                status=response_status

            )

        messages.error(

            request,

            error_message

        )
    else:

        if is_ajax:

            conversation.refresh_from_db()

            return JsonResponse({

                "success": True,

                "conversation_title": conversation.title,

                "user_message": {

                    "id": user_message.pk,

                    "content": user_message.content,

                    "role": user_message.role,

                },

               "assistant_message": {

                    "id": assistant_message.pk,

                    "content": assistant_message.content,

                    "formatted_content": format_ai_response(

                        assistant_message.content

                    ),

                     "role": assistant_message.role,

                }
            })

    return redirect(

        "assistant:conversation_detail",

        pk=conversation.pk

    )


# ==========================================
# RENAME CONVERSATION
# ==========================================

@login_required
@require_POST
def rename_chat(request, pk):

    conversation = get_object_or_404(

        get_user_conversations(request.user),

        pk=pk

    )

    form = RenameConversationForm(

        request.POST

    )

    if form.is_valid():

        AIConversation.objects.filter(

            pk=conversation.pk,

            user=request.user

        ).update(

            title=form.cleaned_data["title"],

            updated_at=timezone.now()

        )

        messages.success(

            request,

            "Conversation renamed successfully."

        )

    else:

        messages.error(

            request,

            "Please enter a valid conversation name."

        )

    return redirect(

        "assistant:conversation_detail",

        pk=conversation.pk

    )


# ==========================================
# CHANGE LANGUAGE
# ==========================================

@login_required
@require_POST
def change_language(request, pk):

    conversation = get_object_or_404(

        get_user_conversations(request.user),

        pk=pk

    )

    form = ConversationForm(request.POST)

    if form.is_valid():

        AIConversation.objects.filter(

            pk=conversation.pk,

            user=request.user

        ).update(

            language=form.cleaned_data["language"],

            updated_at=timezone.now()

        )

        messages.success(

            request,

            "Language preference updated."

        )

    else:

        messages.error(

            request,

            "Invalid language selection."

        )

    return redirect(

        "assistant:conversation_detail",

        pk=conversation.pk

    )


# ==========================================
# DELETE CONVERSATION
# ==========================================

@login_required
@require_POST
def delete_chat(request, pk):

    conversation = get_object_or_404(

        get_user_conversations(request.user),

        pk=pk

    )

    conversation.delete()

    messages.success(

        request,

        "Conversation deleted successfully."

    )

    return redirect("assistant:home")