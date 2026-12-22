from django.core.exceptions import ValidationError

from django.shortcuts import render, redirect

from django.views.decorators.cache import never_cache

from django.views.decorators.csrf import csrf_protect

from django.views.decorators.http import (
    require_GET,
    require_http_methods
)
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from django.core.paginator import Paginator

from django.shortcuts import get_object_or_404

from django.views.decorators.http import require_POST

from accounts.security_views import get_security_layout

from .models import SupportTicket

from .forms import SupportReplyForm

from .services import (

    support_tickets_for_user,

    reply_to_support_ticket

)
from accounts.models import CustomUser

from .forms import GuestContactForm, SupportTicketForm

from .services import create_support_ticket

from .rate_limit import reserve_support_request


@never_cache
@require_http_methods(["GET", "POST"])
@csrf_protect
def contact(request):

    account_contact = (

        request.user.is_authenticated

        and request.user.is_active

        and request.user.is_email_verified

        and request.user.role in [

            CustomUser.Role.FARMER,

            CustomUser.Role.BUYER,

            CustomUser.Role.SELLER

        ]

    )

    form_class = (

        SupportTicketForm

        if account_contact

        else GuestContactForm

    )

    rate_limited = False

    if request.method == "POST":

        if not reserve_support_request(

            request,

            "create"

        ):

            rate_limited = True

            form = form_class()

        else:

            form = form_class(request.POST)

            if form.is_valid():

                try:

                    ticket = create_support_ticket(

                        user=request.user if account_contact else None,

                        data=form.cleaned_data

                    )

                except ValidationError as error:

                    form.add_error(

                        None,

                        "; ".join(error.messages)

                    )

                else:

                    request.session["support_contact_receipt"] = (
                        ticket.ticket_number
                    )

                    return redirect(

                        "support:contact_success"

                    )

    else:

        form = form_class()

    return render(

        request,

        "support/contact.html",

        {

            "form": form,

            "account_contact": account_contact,

            "rate_limited": rate_limited

        },

        status=429 if rate_limited else 200

    )


@never_cache
@require_GET
def contact_success(request):

    ticket_number = request.session.get(

        "support_contact_receipt"

    )

    if not ticket_number:

        return redirect("support:contact")

    return render(

        request,

        "support/contact_success.html",

        {

            "ticket_number": ticket_number

        }

    )

@never_cache
@login_required
@require_GET
def dashboard(request):

    tickets = support_tickets_for_user(

        request.user

    )

    layout_template = get_security_layout(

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

    selected_status = request.GET.get(

        "status",

        "all"

    )

    valid_statuses = [

        "all",

        *SupportTicket.Status.values

    ]

    if selected_status not in valid_statuses:

        selected_status = "all"

    if selected_status != "all":

        tickets = tickets.filter(

            status=selected_status

        )

    paginator = Paginator(tickets, 10)

    page_obj = paginator.get_page(

        request.GET.get("page")

    )

    return render(

        request,

        "support/dashboard.html",

        {

            "layout_template": layout_template,

            "page_obj": page_obj,

            "total_tickets": total_tickets,

            "open_tickets": open_tickets,

            "in_progress_tickets": in_progress_tickets,

            "resolved_tickets": resolved_tickets,

            "closed_tickets": closed_tickets,

            "selected_status": selected_status,

            "support_active": True,

            "active_page": "support"

        }

    )

@never_cache
@login_required
@require_http_methods(["GET", "POST"])
@csrf_protect
def create_ticket(request):

    support_tickets_for_user(request.user)

    layout_template = get_security_layout(

        request.user

    )

    rate_limited = False

    if request.method == "POST":

        if not reserve_support_request(

            request,

            "create"

        ):

            rate_limited = True

            form = SupportTicketForm()

        else:

            form = SupportTicketForm(request.POST)

            if form.is_valid():

                try:

                    ticket = create_support_ticket(

                        user=request.user,

                        data=form.cleaned_data

                    )

                except ValidationError as error:

                    form.add_error(

                        None,

                        "; ".join(error.messages)

                    )

                else:

                    messages.success(

                        request,

                        "Your support ticket has been created successfully."

                    )

                    return redirect(

                        "support:ticket_detail",

                        reference=ticket.reference

                    )

    else:

        form = SupportTicketForm()

    return render(

        request,

        "support/ticket_form.html",

        {

            "form": form,

            "layout_template": layout_template,

            "rate_limited": rate_limited,

            "support_active": True,

            "active_page": "support"

        },

        status=429 if rate_limited else 200

    )

def render_ticket_detail(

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

    return render(

        request,

        "support/ticket_detail.html",

        {

            "layout_template": get_security_layout(

                request.user

            ),

            "ticket": ticket,

            "reply_page": reply_page,

            "reply_form": reply_form,

            "rate_limited": rate_limited,

            "support_active": True,

            "active_page": "support"

        },

        status=status

    )


@never_cache
@login_required
@require_GET
def ticket_detail(request, reference):

    ticket = get_object_or_404(

        support_tickets_for_user(request.user),

        reference=reference

    )

    return render_ticket_detail(

        request,

        ticket,

        SupportReplyForm()

    )

@never_cache
@login_required
@require_POST
@csrf_protect
def ticket_reply(request, reference):

    ticket = get_object_or_404(

        support_tickets_for_user(request.user),

        reference=reference

    )

    if not ticket.can_reply:

        messages.error(

            request,

            "This support ticket is no longer accepting replies."

        )

        return redirect(

            "support:ticket_detail",

            reference=reference

        )

    if not reserve_support_request(

        request,

        "reply"

    ):

        return render_ticket_detail(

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

                staff_reply=False

            )

        except ValidationError as error:

            form.add_error(

                None,

                "; ".join(error.messages)

            )

        else:

            messages.success(

                request,

                "Your reply has been submitted."

            )

            return redirect(

                "support:ticket_detail",

                reference=reference

            )

    ticket.refresh_from_db()

    return render_ticket_detail(

        request,

        ticket,

        form,

        status=400

    )