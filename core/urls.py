from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.views import (
    UserViewSet, BranchViewSet, DepartmentViewSet, ProfileViewSet, AnalyteViewSet,
    PatientViewSet, DiagnosticOrderViewSet, SpecimenViewSet, ResultViewSet,
    InvoiceViewSet, PaymentViewSet, DoctorCommissionEntryViewSet, ShiftRosterViewSet,
    QualityControlRunViewSet, AdverseIncidentViewSet, HL7IngestionView,
    HealthPingView, DashboardStatsView,
    AuthLogoutView, AuthMeView, ReferenceIntervalViewSet,
    DoctorCommissionRuleViewSet, AuditLogViewSet, ConsolidatedPnLView, HL7MessagesView
)
from core.views_bench import MyShiftView, ClockInView, ClockOutView, WorklistView, BenchDashboardView
from core.views_frontdesk import (
    DeskDashboardView, CollectionQueueView, ReceiptView, ReportsReadyView, ReportPickupView, CollectDuesView
)
from core.views_clinician import (
    DoctorDashboardView, DoctorRosterView, DoctorAnalyticsView, DoctorReportsZipView, CommissionStatementView,
    PathologistQueueView, CriticalNotificationListView, ProfileView
)
from core.views_patient import (
    PatientRegisterView, PatientDashboardView, SlotsView, BookingsView, BookingCancelView, BookingTrackView, ReportsVaultView,
    ShareLinkView, SharedReportView, BiomarkersView, HomeVisitStaffView, PhlebotomistTodayView, VisitActionView
)
from core.views_auth import (
    LoginView, MfaVerifyView, ChangePasswordView, SignOutEverywhereView, PreferencesView, MfaManageView,
    PasswordResetRequestView, PasswordResetConfirmView
)
from core.views_system import SyncBatchView, MaintenanceView, SopPdfView
from core.views_public import VerifyView, CertificateView, FraudReportView
from core.views_b2b import ClientViewSet, ClaimsView, ClaimActionView, OverviewView, InvoiceGenerateView, ClaimExportView, PaymentView, RemittanceImportView
from core.views_patientdocs import PatientInvoicesView, DocumentsView, DocumentFileView
from core.views_finance_ops import ExpenseViewSet, AgentViewSet, RefundView
from core.views_compliance import EquipmentViewSet, SopViewSet, CredentialViewSet, PhcBundleView
from core.views_labadmin import (
    BranchDashboardView, TechnicianActivityView, ReconciliationView, DuesLedgerView, PayoutBatchViewSet,
    TestAnalyticsView, FinanceReportView, TestProfitView, TestProfitOrdersView, PhcReadinessView, PhcExportView, InventoryViewSet
)

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'branches', BranchViewSet)
router.register(r'departments', DepartmentViewSet)
router.register(r'profiles', ProfileViewSet)
router.register(r'analytes', AnalyteViewSet)
router.register(r'patients', PatientViewSet)
router.register(r'orders', DiagnosticOrderViewSet)
router.register(r'specimens', SpecimenViewSet)
router.register(r'results', ResultViewSet)
router.register(r'invoices', InvoiceViewSet)
router.register(r'payments', PaymentViewSet)
router.register(r'commissions', DoctorCommissionEntryViewSet)
router.register(r'shifts', ShiftRosterViewSet)
router.register(r'qc-runs', QualityControlRunViewSet)
router.register(r'incidents', AdverseIncidentViewSet)
router.register(r'equipment', EquipmentViewSet)
router.register(r'expenses', ExpenseViewSet)
router.register(r'agents', AgentViewSet)
router.register(r'sops', SopViewSet)
router.register(r'credentials', CredentialViewSet, basename='credential')
router.register(r'reference-intervals', ReferenceIntervalViewSet)
router.register(r'commission-rules', DoctorCommissionRuleViewSet)
router.register(r'audit-log', AuditLogViewSet)
router.register(r'b2b/clients', ClientViewSet)
router.register(r'payout-batches', PayoutBatchViewSet)
router.register(r'inventory', InventoryViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/login/', LoginView.as_view(), name='auth-login'),
    path('api/public/verify/<str:code>/', VerifyView.as_view()),
    path('api/public/verify/<str:code>/certificate.pdf', CertificateView.as_view()),
    path('api/public/fraud-reports/', FraudReportView.as_view()),
    path('api/b2b/overview/', OverviewView.as_view()),
    path('api/b2b/claims/', ClaimsView.as_view()),
    path('api/b2b/claims/export/', ClaimExportView.as_view()),
    path('api/b2b/claims/<int:pk>/<str:act>/', ClaimActionView.as_view()),
    path('api/b2b/invoices/generate/', InvoiceGenerateView.as_view()),
    path('api/b2b/payments/', PaymentView.as_view()),
    path('api/auth/mfa/verify/', MfaVerifyView.as_view()),
    path('api/auth/password/reset-request/', PasswordResetRequestView.as_view()),
    path('api/auth/password/reset/', PasswordResetConfirmView.as_view()),
    path('api/me/password/', ChangePasswordView.as_view()),
    path('api/me/preferences/', PreferencesView.as_view()),
    path('api/me/mfa/<str:action>/', MfaManageView.as_view()),
    path('api/me/sign-out-everywhere/', SignOutEverywhereView.as_view()),
    path('api/auth/logout/', AuthLogoutView.as_view(), name='auth-logout'),
    path('api/auth/me/', AuthMeView.as_view(), name='auth-me'),
    path('api/dashboard/stats/', DashboardStatsView.as_view(), name='dashboard-stats'),
    path('api/patient/register/', PatientRegisterView.as_view()),
    path('api/patient/invoices/', PatientInvoicesView.as_view()),
    path('api/patient-documents/', DocumentsView.as_view()),
    path('api/patient-documents/<int:pk>/file/', DocumentFileView.as_view()),
    path('api/patient/dashboard/', PatientDashboardView.as_view()),
    path('api/patient/slots/', SlotsView.as_view()),
    path('api/patient/bookings/', BookingsView.as_view()),
    path('api/patient/bookings/<int:pk>/cancel/', BookingCancelView.as_view()),
    path('api/patient/bookings/<int:pk>/track/', BookingTrackView.as_view()),
    path('api/patient/reports/', ReportsVaultView.as_view()),
    path('api/patient/reports/<int:order_id>/share/', ShareLinkView.as_view()),
    path('api/share/<str:token>/', SharedReportView.as_view()),
    path('api/patient/biomarkers/', BiomarkersView.as_view()),
    path('api/home-visits/', HomeVisitStaffView.as_view()),
    path('api/home-visits/<int:pk>/assign/', HomeVisitStaffView.as_view()),
    path('api/phlebotomist/today/', PhlebotomistTodayView.as_view()),
    path('api/phlebotomist/visits/<int:pk>/<str:act>/', VisitActionView.as_view()),
    path('api/doctor/dashboard/', DoctorDashboardView.as_view()),
    path('api/doctor/roster/', DoctorRosterView.as_view()),
    path('api/doctor/analytics/', DoctorAnalyticsView.as_view()),
    path('api/doctor/reports.zip', DoctorReportsZipView.as_view()),
    path('api/doctor/commission-statement/', CommissionStatementView.as_view()),
    path('api/pathologist/queue/', PathologistQueueView.as_view()),
    path('api/critical-notifications/', CriticalNotificationListView.as_view()),
    path('api/profile/', ProfileView.as_view()),
    path('api/frontdesk/dashboard/', DeskDashboardView.as_view()),
    path('api/frontdesk/queue/', CollectionQueueView.as_view()),
    path('api/frontdesk/receipt/<int:invoice_id>/', ReceiptView.as_view()),
    path('api/frontdesk/reports/', ReportsReadyView.as_view()),
    path('api/frontdesk/reports/<int:order_id>/pickup/', ReportPickupView.as_view()),
    path('api/frontdesk/collect-dues/', CollectDuesView.as_view()),
    path('api/bench/shift/', MyShiftView.as_view()),
    path('api/bench/clock-in/', ClockInView.as_view()),
    path('api/bench/clock-out/', ClockOutView.as_view()),
    path('api/bench/worklist/', WorklistView.as_view()),
    path('api/bench/dashboard/', BenchDashboardView.as_view()),
    path('api/branch-dashboard/', BranchDashboardView.as_view()),
    path('api/reports/technician-activity/', TechnicianActivityView.as_view()),
    path('api/finance/reconciliation/', ReconciliationView.as_view()),
    path('api/finance/dues/', DuesLedgerView.as_view()),
    path('api/reports/test-analytics/', TestAnalyticsView.as_view()),
    path('api/reports/phc-readiness/', PhcReadinessView.as_view()),
    path('api/reports/phc-readiness/export/', PhcExportView.as_view()),
    path('api/reports/phc-readiness/bundle/', PhcBundleView.as_view()),
    path('api/reports/finance/', FinanceReportView.as_view()),
    path('api/reports/test-profit/', TestProfitView.as_view()),
    path('api/reports/test-profit/<int:profile_id>/', TestProfitOrdersView.as_view()),
    path('api/invoices/<int:pk>/refund/', RefundView.as_view()),
    path('api/b2b/payments/import/', RemittanceImportView.as_view()),
    path('api/hl7/messages/', HL7MessagesView.as_view(), name='hl7-messages'),
    path('api/reports/consolidated-pnl/', ConsolidatedPnLView.as_view(), name='consolidated-pnl'),
    path('api/hl7/ingest/', HL7IngestionView.as_view(), name='hl7-ingest'),
    path('api/v1/health/ping', HealthPingView.as_view(), name='health-ping'),
    path('api/v1/sync/batch', SyncBatchView.as_view(), name='sync-batch'),
    path('api/v1/system/sop.pdf', SopPdfView.as_view()),
    path('api/v1/system/maintenance', MaintenanceView.as_view(), name='system-maintenance'),
    path('api/', include(router.urls)),
]
