from django.contrib import admin
from django.urls import path, include

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('auth_app.api.urls')),
    path('api/', include('contact_app.api.urls')),
   # path('api/', include('board_app.api.urls')),
   # path('api/', include('summary_app.api.urls')),
   # path('api/', include('tasks_app.api.urls')),
   
   # Create JWT Token
   path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
   path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    
    # Der OpenAPI-Schema-Endpunkt (JSON/YAML)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    
    # Swagger-UI:
    path('api/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    
    # ReDoc-UI:
    path('api/schema/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]
