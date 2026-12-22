from io import BytesIO
from xml.sax.saxutils import escape

from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4

from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


GREEN = colors.HexColor("#28794c")

DARK_GREEN = colors.HexColor("#123e28")

LIGHT_GREEN = colors.HexColor("#edf5ef")

BORDER = colors.HexColor("#dce6dd")


def format_amount(amount):

    return f"INR {amount:,.2f}"


def format_date(value):

    if timezone.is_aware(value):

        value = timezone.localtime(value)

    return value.strftime("%d %b %Y, %I:%M %p")


def safe_text(value):

    return escape(str(value or "")).replace(

        "\n",

        "<br/>"

    )


def add_page_footer(canvas, document):

    canvas.saveState()

    width, height = A4

    canvas.setStrokeColor(BORDER)

    canvas.line(36, 45, width - 36, 45)

    canvas.setFont("Helvetica", 9)

    canvas.setFillColor(colors.grey)

    canvas.drawString(

        36,

        30,

        "AgriSetu | Product Order Summary"

    )

    canvas.drawRightString(

        width - 36,

        30,

        f"Page {document.page}"

    )

    canvas.restoreState()


def build_seller_order_summary_pdf(order):

    buffer = BytesIO()

    document = SimpleDocTemplate(

        buffer,

        pagesize=A4,

        rightMargin=36,

        leftMargin=36,

        topMargin=36,

        bottomMargin=60,

        title=f"{order.order_number} - Order Summary",

        author="AgriSetu"

    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(

        name="AgriTitle",

        fontName="Helvetica-Bold",

        fontSize=25,

        leading=30,

        textColor=DARK_GREEN

    ))

    styles.add(ParagraphStyle(

        name="AgriHeading",

        fontName="Helvetica-Bold",

        fontSize=13,

        leading=18,

        textColor=DARK_GREEN,

        spaceBefore=12,

        spaceAfter=10

    ))

    styles.add(ParagraphStyle(

        name="AgriBody",

        fontName="Helvetica",

        fontSize=10,

        leading=15,

        splitLongWords=True

    ))

    styles.add(ParagraphStyle(

        name="AgriTable",

        fontName="Helvetica",

        fontSize=9,

        leading=13,

        splitLongWords=True

    ))

    styles.add(ParagraphStyle(

        name="AgriMuted",

        fontName="Helvetica",

        fontSize=9,

        leading=14,

        textColor=colors.grey

    ))

    styles.add(ParagraphStyle(

        name="AgriTableHeader",

        fontName="Helvetica-Bold",

        fontSize=9,

        leading=13,

        textColor=colors.white

    ))

    story = []

    # Header

    story.append(

        Paragraph("AgriSetu", styles["AgriTitle"])

    )

    story.append(

        Paragraph(

            "Agricultural Marketplace | Product Order Summary",

            styles["AgriMuted"]

        )

    )

    story.append(Spacer(1, 20))

    # Order Information

    story.append(

        Paragraph(

            "Order Information",

            styles["AgriHeading"]

        )

    )

    order_information = [

        ["Order Number", order.order_number],

        ["Order Status", order.get_status_display()],

        ["Seller", order.seller_business_name],

        ["Placed On", format_date(order.created_at)],

        ["Last Updated", format_date(order.updated_at)]

    ]

    customer = order.checkout.customer

    customer_name = (

        customer.get_full_name()

        or customer.username

    )

    order_information.extend([

        ["Customer", customer_name],

        ["Customer Role", customer.get_role_display()],

        [

            "Collection Method",

            order.checkout.get_fulfillment_method_display()

        ]

    ])

    information_rows = [

        [

            Paragraph(

                f"<b>{safe_text(label)}</b>",

                styles["AgriBody"]

            ),

            Paragraph(

                safe_text(value),

                styles["AgriBody"]

            )

        ]

        for label, value in order_information

    ]

    information_table = Table(

        information_rows,

        colWidths=[140, document.width - 140],

        hAlign="LEFT"

    )

    information_table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (0, -1), LIGHT_GREEN),

        ("VALIGN", (0, 0), (-1, -1), "TOP"),

        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),

        ("TOPPADDING", (0, 0), (-1, -1), 8),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 8)

    ]))

    story.append(information_table)

    # Delivery Address

    if order.checkout.delivery_address:

        story.append(

            Paragraph(

                "Delivery Address",

                styles["AgriHeading"]

            )

        )

        story.append(

            Paragraph(

                safe_text(order.checkout.delivery_address),

                styles["AgriBody"]

            )

        )

    # Ordered Products

    story.append(

        Paragraph(

            "Ordered Products",

            styles["AgriHeading"]

        )

    )

    headers = [

        "Product Details",

        "Unit Price",

        "Quantity",

        "Amount"

    ]

    product_rows = [

        [

            Paragraph(label, styles["AgriTableHeader"])

            for label in headers

        ]

    ]

    items = list(order.items.all())

    for item in items:

        product_description = (

            f"<b>{safe_text(item.product_name)}</b>"

            f"<br/>SKU: {safe_text(item.sku)}"

            f"<br/>Package: {safe_text(item.package_size)}"

        )

        product_rows.append([

            Paragraph(

                product_description,

                styles["AgriTable"]

            ),

            Paragraph(

                format_amount(item.price_per_unit),

                styles["AgriTable"]

            ),

            Paragraph(

                str(item.quantity),

                styles["AgriTable"]

            ),

            Paragraph(

                format_amount(item.line_total),

                styles["AgriTable"]

            )

        ])

    product_table = Table(

        product_rows,

        colWidths=[

            document.width * 0.43,

            document.width * 0.22,

            document.width * 0.12,

            document.width * 0.23

        ],

        repeatRows=1,

        hAlign="LEFT"

    )

    product_table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, 0), GREEN),

        ("VALIGN", (0, 0), (-1, -1), "TOP"),

        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),

        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [

            colors.white,

            LIGHT_GREEN

        ]),

        ("TOPPADDING", (0, 0), (-1, -1), 9),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 9)

    ]))

    story.append(product_table)

    story.append(Spacer(1, 20))

    # Order totals

    total_packages = sum(

        item.quantity for item in items

    )

    totals = [

        ["Total Products", str(len(items))],

        ["Total Packages", str(total_packages)],

        ["Total Order Amount", format_amount(order.total_amount)]

    ]

    totals_table = Table(

        [

            [

                Paragraph(

                    f"<b>{safe_text(label)}</b>",

                    styles["AgriBody"]

                ),

                Paragraph(

                    safe_text(value),

                    styles["AgriBody"]

                )

            ]

            for label, value in totals

        ],

        colWidths=[

            document.width * 0.65,

            document.width * 0.35

        ]

    )

    totals_table.setStyle(TableStyle([

        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GREEN),

        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),

        ("TOPPADDING", (0, 0), (-1, -1), 10),

        ("BOTTOMPADDING", (0, 0), (-1, -1), 10)

    ]))

    story.append(totals_table)

    # Payment notice

    story.append(Spacer(1, 20))

    story.append(

        Paragraph(

            "<b>Important:</b> This document is an order summary. "

            "It is not a tax invoice or payment receipt. "

            "Payment collection is not verified by AgriSetu.",

            styles["AgriMuted"]

        )

    )

    story.append(Spacer(1, 10))

    story.append(

        Paragraph(

            "Generated on: "

            + format_date(timezone.now()),

            styles["AgriMuted"]

        )

    )

    document.build(

        story,

        onFirstPage=add_page_footer,

        onLaterPages=add_page_footer

    )

    buffer.seek(0)

    return buffer