from django.urls import path

from . import views


app_name = 'core'


urlpatterns = [

    path(
        '',
        views.home,
        name='home'
    ),
        path(

        "privacy-policy/",

        views.privacy_policy,

        name="privacy_policy"

    ),

    path(

        "terms-and-conditions/",

        views.terms_and_conditions,

        name="terms_and_conditions"

    ),

    path(

        "ai-disclaimer/",

        views.ai_disclaimer,

        name="ai_disclaimer"

    ),
     

]