from django.urls import path

from .views import SignUpView, LoginView, GuestLoginView, RefreshTokenView, LogoutView

urlpatterns = [
    path('sign-up/', SignUpView.as_view(), name="sign-up"),
    path('login/', LoginView.as_view(), name="login"),
    path('guest-login/', GuestLoginView.as_view(), name="guest-login"),
    path('token/refresh/', RefreshTokenView.as_view(), name="refresh"),
    path('logout/', LogoutView.as_view(), name="logout"),
] 