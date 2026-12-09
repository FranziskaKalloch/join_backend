from django.urls import path

from .views import SignUpView, LoginView, GuestLoginView, RefreshTokenView, LogoutView, CurrentUserView, CsrfTokenView

urlpatterns = [
    path('auth/csrf/', CsrfTokenView.as_view(), name="csrf-token"),
    path('auth/user/', CurrentUserView.as_view(), name="current-user"),
    path('sign-up/', SignUpView.as_view(), name="sign-up"),
    path('login/', LoginView.as_view(), name="login"),
    path('guest-login/', GuestLoginView.as_view(), name="guest-login"),
    path('token/refresh/', RefreshTokenView.as_view(), name="refresh"),
    path('logout/', LogoutView.as_view(), name="logout"),
] 