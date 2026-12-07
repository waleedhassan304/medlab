# Design

core/views.py: UserViewSet write roles plus _lab_admin_limits; ProfileViewSet and AnalyteViewSet write roles include LAB_ADMIN; ProfileViewSet.create requires max_discount_percentage; order creation takes the price from the catalogue and enforces per-line, amount and combined ceilings. UI: LabAdminCatalogUsers.jsx (Staff Users, Tests and Prices tabs); front desk maxOf helper.
