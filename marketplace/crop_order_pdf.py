from io import BytesIO
from xml.sax.saxutils import escape

from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


def format_order_date(value):

    if value is None:

        return "Not recorded"

    if timezone.is_aware(value):

        value = timezone.localtime(value)

    return value.strftime("%d %b %Y, %I:%M %p")


def generate_crop_order_pdf(order):

    buffer = BytesIO()

    document = SimpleDocTemplate(

        buffer,

        pagesize=A4,

        rightMargin=40,

        leftMargin=40,

        topMargin=40,

        bottomMargin=40,

        title=f"AgriSetu - {order.order_number}",

        author="AgriSetu"

    )

    styles = getSampleStyleSheet()

    styles["Title"].textColor = colors.HexColor("#143e29")

    styles["Heading2"].textColor = colors.HexColor("#247641")

    story = []

    def paragraph(value):

        return Paragraph(

            escape(str(value)),

            styles["BodyText"]

        )


    # Document header

    story.append(

        Paragraph("AgriSetu", styles["Title"])

    )

    story.append(

        Paragraph("Crop Order Summary", styles["Heading2"])

    )

    story.append(Spacer(1, 12))


    # Order information

    order_data = [

        ["Order Number", order.order_number],

        ["Status", order.get_status_display()],

        ["Crop", order.crop_name],

        ["Quantity", f"{order.quantity_kg:,.2f} kg"],

        ["Price per kg", f"INR {order.price_per_kg:,.2f}"],

        ["Total Order Amount", f"INR {order.total_amount:,.2f}"],

        ["Order Date", format_order_date(order.created_at)]

    ]

    order_table = Table(

        [

            [paragraph(label), paragraph(value)]

            for label, value in order_data

        ],

        colWidths=[155, document.width - 155]

    )

    order_table.setStyle(

        TableStyle([

            ("BACKGROUND", (0, 0), (0, -1),
             colors.HexColor("#eaf3ec")),

            ("GRID", (0, 0), (-1, -1), 0.5,
             colors.HexColor("#dce6dd")),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("TOPPADDING", (0, 0), (-1, -1), 10),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 10)

        ])

    )

    story.append(order_table)

    story.append(Spacer(1, 20))


    # Buyer and farmer information

    story.append(

        Paragraph("Order Participants", styles["Heading2"])

    )

    listing = order.purchase_request.listing

    participant_data = [

        [

            "Buyer",

            order.buyer.get_full_name() or order.buyer.username

        ],

        [

            "Farmer",

            order.farmer.get_full_name() or order.farmer.username

        ],

        [

            "Listing Location",

            f"{listing.village}, {listing.district}, {listing.state}"

        ]

    ]

    participant_table = Table(

        [

            [paragraph(label), paragraph(value)]

            for label, value in participant_data

        ],

        colWidths=[155, document.width - 155]

    )

    participant_table.setStyle(

        TableStyle([

            ("BACKGROUND", (0, 0), (0, -1),
             colors.HexColor("#eaf3ec")),

            ("GRID", (0, 0), (-1, -1), 0.5,
             colors.HexColor("#dce6dd")),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("TOPPADDING", (0, 0), (-1, -1), 10),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 10)

        ])

    )

    story.append(participant_table)

    story.append(Spacer(1, 20))


    # Order tracking information

    story.append(

        Paragraph("Order Tracking", styles["Heading2"])

    )

    story.append(paragraph(

        f"Confirmed: {format_order_date(order.created_at)}"

    ))

    if order.ready_at:

        story.append(paragraph(

            f"Ready for Collection: {format_order_date(order.ready_at)}"

        ))

    if order.completed_at:

        story.append(paragraph(

            f"Completed: {format_order_date(order.completed_at)}"

        ))

    if order.cancelled_at:

        story.append(paragraph(

            f"Cancelled: {format_order_date(order.cancelled_at)}"

        ))

    story.append(Spacer(1, 20))

    story.append(paragraph(

        "Generated on: " + format_order_date(timezone.now())

    ))

    story.append(Spacer(1, 10))

    story.append(paragraph(

        "Payment and collection are arranged offline. "

        "This document is an order summary, not a payment receipt "

        "or tax invoice."

    ))

    document.build(story)

    buffer.seek(0)

    return buffer