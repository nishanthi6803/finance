from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import RegisterView, TransactionViewSet, DashboardDataView, CSVUploadView, ExportPDFView

router = DefaultRouter()
router.register(r'transactions', TransactionViewSet, basename='transaction')

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('dashboard/', DashboardDataView.as_view(), name='dashboard'),
    path('csv-upload/', CSVUploadView.as_view(), name='csv-upload'),
    path('export-pdf/', ExportPDFView.as_view(), name='export-pdf'),
    path('', include(router.urls)),
]
