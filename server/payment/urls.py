from django.urls import path
from payment.views import PaymentList, PaymentActions

urlpatterns = [
    path("payments/", PaymentList.as_view()),
    path("actions/<uuid:pk>/", PaymentActions.as_view()),
]
