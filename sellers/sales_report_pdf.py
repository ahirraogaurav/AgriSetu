from io import BytesIO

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

from .order_pdf import (
    safe_text,
    format_amount,
    format_date
)


GREEN = colors.HexColor("#28794c")

DARK_GREEN = colors.HexColor("#123e28")

LIGHT_GREEN = colors.HexColor("#edf5ef")

BORDER = colors.HexColor("#dce6dd")


def add_sales_footer(canvas, document):

    canvas.saveState()

    width, height = A4

    canvas.setStrokeColor(BORDER)

    canvas.line(36, 45, width - 36, 45)

    canvas.setFont("Helvetica", 9)

    canvas.setFillColor(colors.grey)

    canvas.drawString(

        36,

        30,

        "AgriSetu | Seller Sales Analytics"

    )

    canvas.drawRightString(

        width - 36,

        30,

        f"Page {document.page}"

    )

    canvas.restoreState()


def build_sales_report_pdf(seller, report):

    buffer = BytesIO()

    document = SimpleDocTemplate(

        buffer,

        pagesize=A4,

        leftMargin=36,

        rightMargin=36,

        topMargin=36,

        bottomMargin=60,

        title="AgriSetu Sales Analytics Report",

        author="AgriSetu"

    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(

        name="SalesTitle",

        fontName="Helvetica-Bold",

        fontSize=25,

        leading=30,

        textColor=DARK_GREEN

    ))

    styles.add(ParagraphStyle(

        name="SalesHeading",

        fontName="Helvetica-Bold",

        fontSize=13,

        leading=18,

        textColor=DARK_GREEN,

        spaceBefore=15,

        spaceAfter=10,

        keepWithNext=True

    ))

    styles.add(ParagraphStyle(

        name="SalesBody",

        fontName="Helvetica",

        fontSize=9,

        leading=14,

        splitLongWords=True

    ))

    styles.add(ParagraphStyle(

        name="SalesHeader",

        fontName="Helvetica-Bold",

        fontSize=9,

        leading=13,

        textColor=colors.white

    ))

    styles.add(ParagraphStyle(

        name="SalesMuted",

        fontName="Helvetica",

        fontSize=9,

        leading=14,

        textColor=colors.grey

    ))

    story = []

    def add_table(headers, rows, column_ratios):

        table_data = [

            [

                Paragraph(

                    safe_text(str(header)),

                    styles["SalesHeader"]

                )

                for header in headers

            ]

        ]

        for row in rows:

            table_data.append([

                Paragraph(

                    safe_text(str(value)),

                    styles["SalesBody"]

                )

                for value in row

            ])

        table = Table(

            table_data,

            colWidths=[

                document.width * ratio

                for ratio in column_ratios

            ],

            repeatRows=1,

            hAlign="LEFT"

        )

        table.setStyle(TableStyle([

            ("BACKGROUND", (0, 0), (-1, 0), GREEN),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("GRID", (0, 0), (-1, -1), 0.5, BORDER),

            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [

                colors.white,

                LIGHT_GREEN

            ]),

            ("TOPPADDING", (0, 0), (-1, -1), 8),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 8)

        ]))

        story.append(table)

    # Report header

    story.append(

        Paragraph("AgriSetu", styles["SalesTitle"])

    )

    story.append(

        Paragraph(

            "Seller Sales Analytics Report",

            styles["SalesHeading"]

        )

    )

    story.append(

        Paragraph(

            "Seller: " + safe_text(seller.username),

            styles["SalesBody"]

        )

    )

    story.append(

        Paragraph(

            "Report Period: "

            + report["date_from"].strftime("%d %b %Y")

            + " to "

            + report["date_to"].strftime("%d %b %Y"),

            styles["SalesBody"]

        )

    )

    story.append(

        Paragraph(

            "Generated: " + format_date(timezone.now()),

            styles["SalesMuted"]

        )

    )

    story.append(Spacer(1, 15))

    stats = report["stats"]

    # Sales summary

    story.append(

        Paragraph(

            "Sales Performance Summary",

            styles["SalesHeading"]

        )

    )

    summary_rows = [

        ["Total Orders", stats["total"]],

        ["New Orders", stats["placed"]],

        ["Confirmed Orders", stats["confirmed"]],

        ["Ready Orders", stats["ready"]],

        ["Completed Orders", stats["completed"]],

        ["Cancelled Orders", stats["cancelled"]],

        ["Packages Sold", report["total_packages_sold"]],

        ["Different Products Sold", report["total_products_sold"]],

        [

            "Active Order Value",

            format_amount(stats["active_value"])

        ],

        [

            "Completed Order Value",

            format_amount(stats["completed_value"])

        ],

        [

            "Average Completed Order Value",

            format_amount(report["average_order_value"])

        ]

    ]

    add_table(

        ["Metric", "Value"],

        summary_rows,

        [0.65, 0.35]

    )

    # Monthly analytics

    story.append(

        Paragraph(

            "Monthly Order Performance",

            styles["SalesHeading"]

        )

    )

    monthly_rows = [

        [

            month["month"],

            month["total_orders"],

            month["completed_orders"],

            format_amount(month["completed_value"])

        ]

        for month in report["monthly_sales"]

    ]

    add_table(

        [

            "Month",

            "Total Orders",

            "Completed Orders",

            "Completed Value"

        ],

        monthly_rows,

        [0.25, 0.20, 0.25, 0.30]

    )

    # Best selling products

    story.append(

        Paragraph(

            "Best-Selling Products",

            styles["SalesHeading"]

        )

    )

    product_rows = [

        [

            product["product_name"]

            + "\nSKU: " + product["sku"]

            + "\nPackage: " + product["package_size"],

            product["packages_sold"],

            product["total_orders"],

            format_amount(product["order_value"]),

            f'{product["value_share"]:.1f}%'

        ]

        for product in report["top_products"]

    ]

    if product_rows:

        add_table(

            [

                "Product",

                "Packages",

                "Orders",

                "Order Value",

                "Share"

            ],

            product_rows,

            [0.36, 0.14, 0.14, 0.23, 0.13]

        )

    else:

        story.append(

            Paragraph(

                "No completed product orders in this period.",

                styles["SalesBody"]

            )

        )

    # Report limitations

    story.append(Spacer(1, 20))

    story.append(

        Paragraph(

            "<b>Report Notes:</b> "

            "Monthly figures use order placement dates and "

            "current order statuses. Completed order values "

            "are not verified payments or business profit. "

            "This report is not a tax invoice or payment receipt.",

            styles["SalesMuted"]

        )

    )

    document.build(

        story,

        onFirstPage=add_sales_footer,

        onLaterPages=add_sales_footer

    )

    buffer.seek(0)

    return buffer