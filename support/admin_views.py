from django.contrib import messages

from django.contrib.auth.decorators import login_required

from django.core.exceptions import ValidationError

from django.core.paginator import Paginator

from django.db.models import Q

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404
)

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import (
    require_GET,
    require_POST
)

from .models import SupportTicket

from .forms import (
    SupportReplyForm,
    SupportStatusForm
)

from .services import (
    support_tickets_for_admin,
    reply_to_support_ticket,
    change_support_status,
    STATUS_TRANSITIONS
)

from .rate_limit import reserve_support_request


# ADMIN SUPPORT DASHBOARD

@never_cache
@login_required
@require_GET
def dashboard(request):

    tickets = support_tickets_for_admin(

        request.user

    )

    total_tickets = tickets.count()

    open_tickets = tickets.filter(

        status=SupportTicket.Status.OPEN

    ).count()

    in_progress_tickets = tickets.filter(

        status=SupportTicket.Status.IN_PROGRESS

    ).count()

    resolved_tickets = tickets.filter(

        status=SupportTicket.Status.RESOLVED

    ).count()

    closed_tickets = tickets.filter(

        status=SupportTicket.Status.CLOSED

    ).count()

    guest_tickets = tickets.filter(

        user__isnull=True

    ).count()

    search = request.GET.get("q", "").strip()[:100]

    selected_status = request.GET.get(

        "status",

        "all"

    )

    selected_category = request.GET.get(

        "category",

        "all"

    )

    selected_source = request.GET.get(

        "source",

        "all"

    )

    if selected_status not in [

        "all",

        *SupportTicket.Status.values

    ]:

        selected_status = "all"

    if selected_category not in [

        "all",

        *SupportTicket.Category.values

    ]:

        selected_category = "all"

    if selected_source not in [

        "all",

        "registered",

        "guest"

    ]:

        selected_source = "all"

    if search:

        search_query = (

            Q(subject__icontains=search)

            | Q(contact_name__icontains=search)

            | Q(contact_email__icontains=search)

            | Q(user__username__icontains=search)

        )

        if search.upper().startswith("AGR-S-"):

            number = search[6:]

            if number.isascii() and number.isdigit() and len(number) <= 18:

                search_query |= Q(pk=int(number))

        tickets = tickets.filter(search_query)

    if selected_status != "all":

        tickets = tickets.filter(

            status=selected_status

        )

    if selected_category != "all":

        tickets = tickets.filter(

            category=selected_category

        )

    if selected_source == "registered":

        tickets = tickets.filter(

            user__isnull=False

        )

    elif selected_source == "guest":

        tickets = tickets.filter(

            user__isnull=True

        )

    tickets = tickets.select_related("user")

    paginator = Paginator(tickets, 12)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    return render(

        request,

        "support/admin_dashboard.html",

        {

            "page_obj": page_obj,

            "total_tickets": total_tickets,

            "open_tickets": open_tickets,

            "in_progress_tickets": in_progress_tickets,

            "resolved_tickets": resolved_tickets,

            "closed_tickets": closed_tickets,

            "guest_tickets": guest_tickets,

            "search": search,

            "selected_status": selected_status,

            "selected_category": selected_category,

            "selected_source": selected_source,

            "category_choices": SupportTicket.Category.choices,

            "status_choices": SupportTicket.Status.choices,

            "admin_support_active": True,

            "active_page": "support_management"

        }

    )


# RENDER TICKET DETAILS

def render_admin_ticket(

    request,

    ticket,

    reply_form,

    status=200,

    rate_limited=False

):

    replies = ticket.replies.select_related(

        "author"

    ).order_by(

        "created_at",

        "pk"

    )

    paginator = Paginator(replies, 30)

    reply_page = paginator.get_page(

        request.GET.get("page") or paginator.num_pages

    )

    status_form = SupportStatusForm(

        initial={"status": ticket.status}

    )

    available_statuses = STATUS_TRANSITIONS.get(

        ticket.status,

        set()

    )

    status_form.fields["status"].choices = [

        (value, label)

        for value, label in SupportTicket.Status.choices

        if value == ticket.status

        or value in available_statuses

    ]

    return render(

        request,

        "support/admin_ticket_detail.html",

        {

            "ticket": ticket,

            "reply_page": reply_page,

            "reply_form": reply_form,

            "status_form": status_form,

            "rate_limited": rate_limited,

            "admin_support_active": True,

            "active_page": "support_management"

        },

        status=status

    )


# VIEW TICKET

@never_cache
@login_required
@require_GET
def ticket_detail(request, reference):

    ticket = get_object_or_404(

        support_tickets_for_admin(request.user).select_related("user"),

        reference=reference

    )

    return render_admin_ticket(

        request,

        ticket,

        SupportReplyForm()

    )


# ADMINISTRATOR REPLY

@never_cache
@login_required
@require_POST
@csrf_protect
def ticket_reply(request, reference):

    ticket = get_object_or_404(

        support_tickets_for_admin(request.user),

        reference=reference

    )

    if ticket.is_guest_ticket:

        messages.error(

            request,

            "Please respond to guest inquiries using email."

        )

        return redirect(

            "support:admin_ticket_detail",

            reference=reference

        )

    if not ticket.can_reply:

        messages.error(

            request,

            "This ticket is no longer accepting replies."

        )

        return redirect(

            "support:admin_ticket_detail",

            reference=reference

        )

    if not reserve_support_request(

        request,

        "reply"

    ):

        return render_admin_ticket(

            request,

            ticket,

            SupportReplyForm(),

            status=429,

            rate_limited=True

        )

    form = SupportReplyForm(request.POST)

    if form.is_valid():

        try:

            reply_to_support_ticket(

                user=request.user,

                ticket_reference=reference,

                message=form.cleaned_data["message"],

                staff_reply=True

            )

        except ValidationError as error:

            form.add_error(

                None,

                "; ".join(error.messages)

            )

        else:

            messages.success(

                request,

                "Support reply submitted successfully."

            )

            return redirect(

                "support:admin_ticket_detail",

                reference=reference

            )

    ticket.refresh_from_db()

    return render_admin_ticket(

        request,

        ticket,

        form,

        status=400

    )


# CHANGE SUPPORT TICKET STATUS

@never_cache
@login_required
@require_POST
@csrf_protect
def ticket_status(request, reference):

    ticket = get_object_or_404(

        support_tickets_for_admin(request.user),

        reference=reference

    )

    form = SupportStatusForm(request.POST)

    if form.is_valid():

        try:

            change_support_status(

                user=request.user,

                ticket_reference=ticket.reference,

                new_status=form.cleaned_data["status"]

            )

        except ValidationError as error:

            messages.error(

                request,

                "; ".join(error.messages)

            )

        else:

            messages.success(

                request,

                "Support ticket status updated successfully."

            )

    else:

        messages.error(

            request,

            "Invalid ticket status."

        )

    return redirect(

        "support:admin_ticket_detail",

        reference=reference

    )