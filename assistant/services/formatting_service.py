import markdown

import nh3


ALLOWED_TAGS = {

    "p",

    "br",

    "strong",

    "em",

    "b",

    "i",

    "h1",

    "h2",

    "h3",

    "h4",

    "h5",

    "h6",

    "ul",

    "ol",

    "li",

    "blockquote",

    "pre",

    "code",

    "hr",

    "table",

    "thead",

    "tbody",

    "tr",

    "th",

    "td",

}


def format_ai_response(content):

    if not content:

        return ""

    html_content = markdown.markdown(

        content,

        extensions=[

            "fenced_code",

            "tables",

            "sane_lists"

        ]

    )

    safe_html = nh3.clean(

        html_content,

        tags=ALLOWED_TAGS,

        attributes={},

        strip_comments=True

    )

    return safe_html