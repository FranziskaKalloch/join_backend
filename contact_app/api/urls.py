from django.urls import path

from .views import ContactListCreateView, ContactRetrieveUpdateView

urlpatterns = [
    path('contact/', ContactListCreateView.as_view(), name="contact-list"), # get and post method
    path('contact/<int:id>/', ContactRetrieveUpdateView.as_view(), name="update-contact") # unterstützt GET, PUT und PATCH
]
