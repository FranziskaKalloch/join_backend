from django.urls import path

from .views import SignUpView, LoginView, GuestLoginView

urlpatterns = [
    path('sign-up/', SignUpView.as_view(), name="sign-up"),
    path('login/', LoginView.as_view(), name="login"),
    path('guest-login/', GuestLoginView.as_view(), name="guest-login"),
] 