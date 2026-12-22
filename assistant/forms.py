from django import forms

from django.conf import settings

from .models import AIConversation


class ConversationForm(forms.Form):

    language = forms.ChoiceField(

        choices=AIConversation.Language.choices,

        initial=AIConversation.Language.AUTO,

        widget=forms.Select(attrs={

            "class": "assistant-language-select"

        })

    )


class AIMessageForm(forms.Form):

    content = forms.CharField(

        max_length=settings.GROQ_MAX_USER_MESSAGE_LENGTH,

        strip=True,

        widget=forms.Textarea(attrs={

            "class": "assistant-input",

            "placeholder":
                "Ask AgriSetu AI Assistant...",

            "rows": 2,

            "autocomplete": "off"

        })

    )


class RenameConversationForm(forms.Form):

    title = forms.CharField(

        max_length=120,

        strip=True,

        widget=forms.TextInput(attrs={

            "class": "form-control",

            "placeholder": "Conversation name"

        })

    )