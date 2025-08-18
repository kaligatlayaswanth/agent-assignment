from django.urls import path
from .views import (
    OrganizationCreateView, UserRegisterView, AgentInstanceCreateView,
    DataSourceCreateView, DataSourceUploadView, DataSourceLinkView,
    DataSourceTestView, DataSourcePreviewView, DailyNarrativesView,
    AgentNarrativesView, HealthCheckView, AgentMetricsView, ArticleCreateView
)

urlpatterns = [
    path('organizations/', OrganizationCreateView.as_view(), name='organization-create'),
    path('users/register/', UserRegisterView.as_view(), name='user-register'),
    path('agent-instances/', AgentInstanceCreateView.as_view(), name='agent-instance-create'),
    path('data-sources/', DataSourceCreateView.as_view(), name='data-source-create'),
    path('data-sources/upload/', DataSourceUploadView.as_view(), name='data-source-upload'),
    path('agent-instances/<int:instance_id>/datasources/', DataSourceLinkView.as_view(), name='data-source-link'),
    path('data-sources/<uuid:id>/test/', DataSourceTestView.as_view(), name='data-source-test'),
    path('data-sources/<uuid:id>/preview/', DataSourcePreviewView.as_view(), name='data-source-preview'),
    path('narratives/daily/<str:date>/', DailyNarrativesView.as_view(), name='daily-narratives'),
    path('narratives/agent/<int:instance_id>/', AgentNarrativesView.as_view(), name='agent-narratives'),
    path('health/', HealthCheckView.as_view(), name='health-check'),
    path('agent-instances/<int:id>/metrics/', AgentMetricsView.as_view(), name='agent-metrics'),
    path('agent-instances/<int:instance_id>/articles/', ArticleCreateView.as_view(), name='article-create'),
]