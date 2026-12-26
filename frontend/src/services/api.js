/**
 * MedLab LIMS Enterprise API Service
 * Connects frontend workstations to live Django REST framework endpoints
 * with automatic fallback to local offline contingency buffer (Page 59).
 */
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Company-wide lists. The branch switcher must not hide users (new ones have no branch yet), branches or catalogue rows.
const GLOBAL_PAGES = /^\/(users|branches|departments|analytes|profiles|commission-rules|hl7|audit)/;
// Attach the DRF auth token to every request; drop the session on 401.
apiClient.interceptors.request.use((config) => {
  const stored = getStoredAuthUser();
  if (stored && stored.token) {
    config.headers.Authorization = `Token ${stored.token}`;
    const br = localStorage.getItem('medlab_active_branch');
    if (br && stored.role === 'SUPER_ADMIN' && (config.method || 'get') === 'get' && !GLOBAL_PAGES.test(config.url || '') && !(config.params && config.params.branch)) config.params = { ...config.params, branch: br };
  }
  return config;
});
apiClient.interceptors.response.use(
  (res) => res,
  (err) => {
    const url = err.config?.url || '';
    if (err.response?.status === 401 && !url.includes('/auth/login') && getStoredAuthUser()) {
      setStoredAuthUser(null);
      window.location.reload();
    }
    return Promise.reject(err);
  }
);
// Offline queue in localStorage (Page 59 specification)
const OFFLINE_QUEUE_KEY = 'medlab_offline_queue';

export const getOfflineQueue = () => {
  try {
    return JSON.parse(localStorage.getItem(OFFLINE_QUEUE_KEY) || '[]');
  } catch (e) {
    return [];
  }
};

export const enqueueOfflineAction = (action) => {
  const queue = getOfflineQueue();
  queue.push({
    ...action,
    timestamp: new Date().toISOString(),
    id: `OFFLINE-${Date.now()}-${Math.random().toString(36).substr(2, 5)}`
  });
  localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify(queue));
};

export const saveOfflineQueue = (queue) => {
  localStorage.setItem(OFFLINE_QUEUE_KEY, JSON.stringify(queue));
};
export const clearOfflineQueue = () => {
  localStorage.removeItem(OFFLINE_QUEUE_KEY);
};

// Helper to extract list from DRF paginated { count, results: [] } or direct array
const extractResults = (data) => {
  if (!data) return [];
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.results)) return data.results;
  return [];
};

// ----------------------------------------------------------------------
// Live Database API Methods (All Data & State from PostgreSQL Backend)
// ----------------------------------------------------------------------

// 1. Dashboard Metrics & Analytics
export const getDashboardStats = async () => {
  try {
    const res = await apiClient.get('/dashboard/stats/');
    return res.data;
  } catch (err) {
    console.warn('Dashboard stats API offline, using local metrics', err);
    return null;
  }
};

// 2. Patient Demographics & Records
export const getPatients = async (query = '') => {
  try {
    const url = query ? `/patients/search/?q=${encodeURIComponent(query)}` : '/patients/';
    const res = await apiClient.get(url);
    return extractResults(res.data);
  } catch (err) {
    console.warn('Patients API offline', err);
    return [];
  }
};

export const createPatient = async (patientData) => {
  try {
    const res = await apiClient.post('/patients/', patientData);
    return { success: true, data: res.data };
  } catch (err) {
    console.error('Failed to create patient', err);
    return { success: false, error: err.response?.data || 'Failed to save patient record' };
  }
};

export const getPatientHistory = async (patientId) => {
  try {
    const res = await apiClient.get(`/patients/${patientId}/history/`);
    return res.data;
  } catch (err) {
    console.warn('Failed to load patient history', err);
    return null;
  }
};

export const getDoctors = async () => {
  try {
    const res = await apiClient.get('/users/?role=REFERRING_DOCTOR');
    return extractResults(res.data);
  } catch (err) {
    return [];
  }
};

export const createDoctor = async (doctorData) => {
  try {
    const res = await apiClient.post('/users/add_doctor/', doctorData);
    return { success: true, data: res.data };
  } catch (err) {
    return { success: false, error: err.response?.data?.error || 'Failed to add doctor to system' };
  }
};

// 3. Diagnostic Orders & Life-cycle
export const getOrders = async () => {
  try {
    const res = await apiClient.get('/orders/');
    return extractResults(res.data);
  } catch (err) {
    console.warn('Orders API offline', err);
    return [];
  }
};

export const verifyOrder = async (orderId) => {
  try {
    const res = await apiClient.post(`/orders/${orderId}/verify_order/`);
    return res.data;
  } catch (err) {
    if (err.response) return { status: 'ERROR', error: err.response.data?.error || err.response.data?.detail || 'The server rejected this request.' };
    enqueueOfflineAction({ type: 'VERIFY_ORDER', orderId });
    return { status: 'QUEUED_OFFLINE', message: 'Action buffered locally in offline SQLite cache.' };
  }
};

export const createOrderWithBilling = async (payload) => {
  try {
    const res = await apiClient.post('/orders/create_order_with_billing/', payload);
    return res.data;
  } catch (err) {
    if (err.response) return { status: 'ERROR', error: err.response.data?.error || err.response.data?.detail || 'The server rejected this request.' };
    enqueueOfflineAction({ type: 'CREATE_ORDER', payload });
    return { status: 'QUEUED_OFFLINE', message: 'Order and payment split buffered offline.' };
  }
};

// 4. Specimens & Cold Chain
export const getSpecimens = async () => {
  try {
    const res = await apiClient.get('/specimens/');
    return extractResults(res.data);
  } catch (err) {
    return [];
  }
};

export const confirmSpecimenCollection = async (specimenId, temperature = '4.2 C') => {
  try {
    const res = await apiClient.post(`/specimens/${specimenId}/confirm_collection/`, { temperature });
    return res.data;
  } catch (err) {
    if (err.response) return { status: 'ERROR', error: err.response.data?.error || err.response.data?.detail || 'The server rejected this request.' };
    enqueueOfflineAction({ type: 'CONFIRM_COLLECTION', specimenId, temperature });
    return { status: 'QUEUED_OFFLINE', message: 'Cold chain collection logged to local buffer.' };
  }
};

// 5. Test Results & Analytes
export const getResults = async () => {
  try {
    const res = await apiClient.get('/results/');
    return extractResults(res.data);
  } catch (err) {
    return [];
  }
};

export const updateResultValue = async (resultId, measuredValue) => {
  try {
    const res = await apiClient.patch(`/results/${resultId}/`, { measured_value: measuredValue });
    return res.data;
  } catch (err) {
    if (err.response) return { status: 'ERROR', error: err.response.data?.error || err.response.data?.detail || 'The server rejected this request.' };
    enqueueOfflineAction({ type: 'UPDATE_RESULT', resultId, measuredValue });
    return { status: 'QUEUED_OFFLINE' };
  }
};

// 6. Test Catalog Profiles & Analytes
export const getProfiles = async () => {
  try {
    const res = await apiClient.get('/profiles/');
    return extractResults(res.data);
  } catch (err) {
    return [];
  }
};

export const updateProfileDiscountPolicy = async (profileId, maxDiscountPercentage) => {
  try {
    const res = await apiClient.post(`/profiles/${profileId}/update_discount_policy/`, {
      max_discount_percentage: maxDiscountPercentage
    });
    return { success: true, data: res.data };
  } catch (err) {
    return { success: false, error: err.response?.data?.error || 'Failed to update discount policy' };
  }
};

// 7. Branches & Franchise Network
export const getBranches = async () => {
  try {
    const res = await apiClient.get('/branches/');
    return extractResults(res.data);
  } catch (err) {
    return [];
  }
};

// 8. Finance, Doctor Commissions & Settlements
export const getDoctorCommissions = async () => {
  try {
    const res = await apiClient.get('/commissions/');
    return extractResults(res.data);
  } catch (err) {
    return [];
  }
};

export const settleDoctorCommission = async (commissionId) => {
  try {
    const res = await apiClient.post(`/commissions/${commissionId}/settle_payout/`);
    return res.data;
  } catch (err) {
    if (err.response) return { status: 'ERROR', error: err.response.data?.error || err.response.data?.detail || 'The server rejected this request.' };
    enqueueOfflineAction({ type: 'SETTLE_COMMISSION', commissionId });
    return { status: 'QUEUED_OFFLINE', message: 'IBFT settlement queued offline.' };
  }
};

// 9. Shifts & Attendance Rosters
export const getShiftRosters = async () => {
  try {
    const res = await apiClient.get('/shifts/');
    return extractResults(res.data);
  } catch (err) {
    return [];
  }
};

// 10. Quality Control & Calibrators
export const getQualityControlRuns = async () => {
  try {
    const res = await apiClient.get('/qc-runs/');
    return extractResults(res.data);
  } catch (err) {
    return [];
  }
};

// 11. Authentication (Sign In & Sign Out)
const AUTH_USER_KEY = 'medlab_auth_user';

export const getStoredAuthUser = () => {
  try {
    const data = localStorage.getItem(AUTH_USER_KEY);
    return data ? JSON.parse(data) : null;
  } catch (e) {
    return null;
  }
};

export const setStoredAuthUser = (user) => {
  if (user) {
    localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user));
  } else {
    localStorage.removeItem(AUTH_USER_KEY);
  }
};

export const loginUser = async (username, password) => {
  try {
    const res = await apiClient.post('/auth/login/', { username, password });
    if (res.data && res.data.mfa_required) {
      return { success: false, mfaRequired: true, challengeId: res.data.challenge_id };
    }
    if (res.data && res.data.token) {
      setStoredAuthUser(res.data);
    }
    return { success: true, user: res.data };
  } catch (err) {
    const errorMessage = err.response?.data?.error || 'Unable to sign in. Check the server connection.';
    return { success: false, error: errorMessage };
  }
};
export const verifyMfa = async (challengeId, code) => {
  try {
    const res = await apiClient.post('/auth/mfa/verify/', { challenge_id: challengeId, code });
    setStoredAuthUser(res.data);
    return { success: true, user: res.data };
  } catch (err) {
    return { success: false, error: err.response?.data?.error || 'Verification failed.' };
  }
};export const logoutUser = async () => {
  try {
    await apiClient.post('/auth/logout/');
  } catch (e) {
    // ignore
  } finally {
    setStoredAuthUser(null);
  }
  return { success: true };
};

// ----------------------------------------------------------------------
// Super Admin (Pages 2 to 7, 56). Each returns { success, data, error }.
// ----------------------------------------------------------------------
const describeError = (err) => {
  const d = err.response?.data;
  if (!d) return 'Unable to reach the server.';
  if (typeof d === 'string') return d;
  if (d.error) return d.error;
  if (d.detail) return d.detail;
  return Object.entries(d).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(' ') : v}`).join('; ');
};
const call = async (method, url, data, config) => {
  try {
    const res = await apiClient.request({ method, url, data, ...config });
    return { success: true, data: res.data };
  } catch (err) {
    return { success: false, error: describeError(err) };
  }
};
const listOf = async (url, params) => {
  const r = await call('get', url, undefined, { params });
  return r.success ? extractResults(r.data) : [];
};
export const getUsers = (params) => listOf('/users/', params);
export const createUser = (payload) => call('post', '/users/', payload);
export const updateUser = (id, payload) => call('patch', `/users/${id}/`, payload);
export const deactivateUser = (id) => call('post', `/users/${id}/deactivate/`);
export const setUserPassword = (id, password) => call('post', `/users/${id}/set_password/`, { password });
export const createProfile = (payload) => call('post', '/profiles/', payload);
export const updateProfile = (id, payload) => call('patch', `/profiles/${id}/`, payload);
export const getDepartments = () => listOf('/departments/');
export const getAnalytes = () => listOf('/analytes/');
export const createAnalyte = (payload) => call('post', '/analytes/', payload);
export const getCommissionRules = () => listOf('/commission-rules/');
export const createCommissionRule = (payload) => call('post', '/commission-rules/', payload);
export const updateCommissionRule = (id, payload) => call('patch', `/commission-rules/${id}/`, payload);
export const createBranch = (payload) => call('post', '/branches/', payload);
export const updateBranch = (id, payload) => call('patch', `/branches/${id}/`, payload);
export const getAuditLog = (params) => listOf('/audit-log/', params);
export const exportAuditLog = async (params) => {
  try {
    const res = await apiClient.get('/audit-log/export/', { params, responseType: 'blob' });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'audit-log.csv';
    a.click();
    URL.revokeObjectURL(url);
    return { success: true };
  } catch (err) {
    return { success: false, error: describeError(err) };
  }
};
export const getHl7Messages = () => listOf('/hl7/messages/');
export const sendHl7Test = (rawMessage) => call('post', '/hl7/ingest/', { raw_message: rawMessage });
export const getConsolidatedPnl = (params) => call('get', '/reports/consolidated-pnl/', undefined, { params });
// ----------------------------------------------------------------------
// Lab Admin (Pages 8 to 18)
// ----------------------------------------------------------------------
const download = async (url, filename, params) => {
  try {
    const res = await apiClient.get(url, { params, responseType: 'blob' });
    const href = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = href;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(href);
    return { success: true };
  } catch (err) {
    return { success: false, error: describeError(err) };
  }
};
export const getBranchDashboard = () => call('get', '/branch-dashboard/');
export const getShiftWeek = (start) => call('get', '/shifts/week/', undefined, { params: { start } });
export const createShift = (payload) => call('post', '/shifts/', payload);
export const deleteShift = (id) => call('delete', `/shifts/${id}/`);
export const publishShiftWeek = (start) => call('post', '/shifts/publish_week/', { start });
export const getTechnicianActivity = (params) => call('get', '/reports/technician-activity/', undefined, { params });
export const getReconciliation = (date) => call('get', '/finance/reconciliation/', undefined, { params: { date } });
export const closeCashDay = (payload) => call('post', '/finance/reconciliation/', payload);
export const getDuesLedger = () => call('get', '/finance/dues/');
export const collectInvoicePayment = (invoiceId, payload) => call('post', `/invoices/${invoiceId}/collect/`, payload);
export const getCommissionSummary = () => call('get', '/commissions/summary/');
export const getUnsettledCommissions = async () => {
  const r = await call('get', '/commissions/', undefined, { params: { page_size: 200 } });
  return r.success ? extractResults(r.data).filter((c) => !c.is_settled) : [];
};
export const createPayoutBatch = (entryIds) => call('post', '/payout-batches/', { entry_ids: entryIds });
export const getPayoutBatches = () => listOf('/payout-batches/');
export const downloadPayoutBatch = (id, reference) => download(`/payout-batches/${id}/export/`, `${reference}.csv`);
export const getTestAnalytics = (params) => call('get', '/reports/test-analytics/', undefined, { params });
export const getPhcReadiness = () => call('get', '/reports/phc-readiness/');
export const downloadPhcBundle = () => download('/reports/phc-readiness/bundle/', 'phc-audit-bundle.zip');
export const getInventory = () => listOf('/inventory/');
export const createInventoryItem = (payload) => call('post', '/inventory/', payload);
export const receiveStock = (id, quantity) => call('post', `/inventory/${id}/receive/`, { quantity });
export const consumeStock = (id, quantity) => call('post', `/inventory/${id}/consume/`, { quantity });
export const downloadPurchaseOrder = () => download('/inventory/purchase-order/', 'purchase-order.csv');
export const getIncidents = () => listOf('/incidents/');
export const createIncident = (payload) => call('post', '/incidents/', payload);
export const resolveIncident = (id, payload) => call('post', `/incidents/${id}/resolve/`, payload);
// ----------------------------------------------------------------------
// Technician bench (Pages 19 to 27)
// ----------------------------------------------------------------------
export const getBenchShift = () => call('get', '/bench/shift/');
export const clockIn = () => call('post', '/bench/clock-in/');
export const clockOut = (payload) => call('post', '/bench/clock-out/', payload);
export const getBenchDashboard = () => call('get', '/bench/dashboard/');
export const getWorklist = () => call('get', '/bench/worklist/');
export const lookupSpecimen = (barcode) => call('get', '/specimens/lookup/', undefined, { params: { barcode } });
export const getSpecimensByStatus = (status) => listOf('/specimens/', { status });
export const accessionSpecimen = (id, payload) => call('post', `/specimens/${id}/accession/`, payload);
export const rejectSpecimen = (id, payload) => call('post', `/specimens/${id}/reject/`, payload);
export const enterResult = (id, value, deltaConfirmed = false, reason = '') => call('post', `/results/${id}/enter/`, { value, delta_confirmed: deltaConfirmed, reason });
export const getQcSeries = (analyte, level) => call('get', '/qc-runs/series/', undefined, { params: { analyte, level } });
export const getQcRuns = () => listOf('/qc-runs/');
export const recordQcRun = (payload) => call('post', '/qc-runs/record/', payload);
export const saveQcCorrectiveAction = (id, text) => call('post', `/qc-runs/${id}/corrective_action/`, { corrective_action: text });
export const getCriticalResults = () => call('get', '/results/critical/');
export const notifyCriticalResult = (id, payload) => call('post', `/results/${id}/notify_critical/`, payload);
// ----------------------------------------------------------------------
// Front desk (Pages 28 to 37). Payments are recorded by the cashier, no gateway.
// ----------------------------------------------------------------------
export const getDeskDashboard = () => call('get', '/frontdesk/dashboard/');
export const getCollectionQueue = () => call('get', '/frontdesk/queue/');
export const collectSpecimenAtDesk = (id, payload) => call('post', `/specimens/${id}/confirm_collection/`, payload);
export const getReceipt = (invoiceId) => call('get', `/frontdesk/receipt/${invoiceId}/`);
export const getReadyReports = (q) => call('get', '/frontdesk/reports/', undefined, { params: { q } });
export const logReportPickup = (orderId, payload) => call('post', `/frontdesk/reports/${orderId}/pickup/`, payload);
export const collectPatientDues = (patientId, payments) => call('post', '/frontdesk/collect-dues/', { patient_id: patientId, payments });
// ----------------------------------------------------------------------
// Doctor (Pages 38 to 43) and Pathologist (Pages 49 to 52)
// ----------------------------------------------------------------------
const openPdf = async (url) => {
  try {
    const res = await apiClient.get(url, { responseType: 'blob' });
    window.open(URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' })), '_blank');
    return { success: true };
  } catch (err) {
    let msg = describeError(err);
    if (err.response?.data instanceof Blob) { try { msg = JSON.parse(await err.response.data.text()).error || msg; } catch (e) { /* keep msg */ } }
    return { success: false, error: msg };
  }
};
export const getDoctorDashboard = () => call('get', '/doctor/dashboard/');
export const getDoctorRoster = (q) => call('get', '/doctor/roster/', undefined, { params: { q } });
export const getDoctorAnalytics = () => call('get', '/doctor/analytics/');
export const viewReportPdf = (orderId) => openPdf(`/orders/${orderId}/report_pdf/`);
export const downloadReportsZip = (ids) => download('/doctor/reports.zip', 'reports.zip', { ids: ids.join(',') });
export const downloadCommissionStatement = (month) => download('/doctor/commission-statement/', `commission-${month}.pdf`, { month });
export const getAnalyteTrend = (patient, analyte) => call('get', '/results/trend/', undefined, { params: { patient, analyte } });
export const getMyProfile = () => call('get', '/profile/');
export const updateMyProfile = (payload) => call('patch', '/profile/', payload);
export const uploadMySignature = (file) => { const fd = new FormData(); fd.append('digital_signature', file); return call('post', '/profile/', fd, { headers: { 'Content-Type': 'multipart/form-data' } }); };
export const getPathologistQueue = () => call('get', '/pathologist/queue/');
export const signOrder = (orderId, password, pendingReason = '') => call('post', `/orders/${orderId}/sign_report/`, { password, release_with_pending_reason: pendingReason });
export const saveNarrative = (orderId, text) => call('post', `/orders/${orderId}/narrative/`, { text });
export const getCriticalLog = () => call('get', '/critical-notifications/');
// ----------------------------------------------------------------------
// Patient portal (Pages 44 to 48) and home collection (Pages 34, 53, 54)
// ----------------------------------------------------------------------
export const registerPatient = (payload) => call('post', '/patient/register/', payload);
export const getPatientDashboard = () => call('get', '/patient/dashboard/');
export const getBookingSlots = (date) => call('get', '/patient/slots/', undefined, { params: { date } });
export const getBookings = () => listOf('/patient/bookings/');
export const createBooking = (payload) => call('post', '/patient/bookings/', payload);
export const cancelBooking = (id) => call('post', `/patient/bookings/${id}/cancel/`);
export const trackBooking = (id) => call('get', `/patient/bookings/${id}/track/`);
export const getPatientReports = () => call('get', '/patient/reports/');
export const createShareLink = (orderId) => call('post', `/patient/reports/${orderId}/share/`);
export const getBiomarkers = () => call('get', '/patient/biomarkers/');
export const getHomeVisits = () => call('get', '/home-visits/');
export const assignHomeVisit = (id, phlebotomist) => call('post', `/home-visits/${id}/assign/`, { phlebotomist });
export const getPhlebotomistToday = () => call('get', '/phlebotomist/today/');
export const visitAction = (id, act, payload = {}) => call('post', `/phlebotomist/visits/${id}/${act}/`, payload);
// ----------------------------------------------------------------------
// Account and security (Pages 57, 58), offline sync (59), public verify (60), corporate billing (55)
// ----------------------------------------------------------------------
export const requestPasswordReset = (identifier) => call('post', '/auth/password/reset-request/', { identifier });
export const confirmPasswordReset = (token, newPassword) => call('post', '/auth/password/reset/', { token, new_password: newPassword });
export const changeMyPassword = (current, next) => call('post', '/me/password/', { current_password: current, new_password: next });
export const getMyPreferences = () => call('get', '/me/preferences/');
export const saveMyPreferences = (prefs) => call('put', '/me/preferences/', prefs);
export const mfaSetup = () => call('post', '/me/mfa/setup/');
export const mfaEnable = (pending, code) => call('post', '/me/mfa/enable/', { pending, code });
export const mfaDisable = (password, code) => call('post', '/me/mfa/disable/', { password, code });
export const signOutEverywhere = () => call('post', '/me/sign-out-everywhere/');
export const syncOfflineQueue = (actions) => call('post', '/v1/sync/batch', { actions: actions.map((a) => ({ ...a, client_id: a.id })) });
export const getMaintenance = () => call('get', '/v1/system/maintenance');
export const setMaintenance = (readOnly, message) => call('post', '/v1/system/maintenance', { read_only: readOnly, message });
export const openSopPdf = () => openPdf('/v1/system/sop.pdf');
export const verifyReportCode = (code) => call('get', `/public/verify/${encodeURIComponent(code)}/`);
export const reportFraud = (payload) => call('post', '/public/fraud-reports/', payload);
export const openCertificate = (code) => openPdf(`/public/verify/${encodeURIComponent(code)}/certificate.pdf`);
export const getB2bClients = () => listOf('/b2b/clients/');
export const saveB2bClient = (payload, id) => (id ? call('patch', `/b2b/clients/${id}/`, payload) : call('post', '/b2b/clients/', payload));
export const getB2bOverview = () => call('get', '/b2b/overview/');
export const getB2bClaims = (params) => call('get', '/b2b/claims/', undefined, { params });
export const createB2bClaim = (payload) => call('post', '/b2b/claims/', payload);
export const b2bClaimAction = (id, act, payload = {}) => call('post', `/b2b/claims/${id}/${act}/`, payload);
export const generateB2bInvoice = (client, period) => call('post', '/b2b/invoices/generate/', { client, period });
export const downloadB2bInvoicePdf = (client, period) => download('/b2b/invoices/generate/', `corporate-invoice-${period}.pdf`, { client, period });
export const downloadB2bClaims = (client, period) => download('/b2b/claims/export/', 'claims.csv', { client, period });
export const recordB2bPayment = (client, amount, reference) => call('post', '/b2b/payments/', { client, amount, reference });
export const getPatientInvoices = () => call('get', '/patient/invoices/');
export const getPatientDocuments = (patient) => call('get', '/patient-documents/', undefined, { params: patient ? { patient } : {} });
export const uploadPatientDocument = (file, kind, patient) => { const fd = new FormData(); fd.append('file', file); fd.append('kind', kind); if (patient) fd.append('patient', patient); return call('post', '/patient-documents/', fd, { headers: { 'Content-Type': 'multipart/form-data' } }); };
export const downloadPatientDocument = (id, name) => download(`/patient-documents/${id}/file/`, name);
export const getEquipment = () => listOf('/equipment/');
export const createEquipment = (p) => call('post', '/equipment/', p);
export const calibrateEquipment = (id, p) => call('post', `/equipment/${id}/calibrate/`, p);
export const getSops = () => listOf('/sops/');
export const createSop = (p) => call('post', '/sops/', p);
export const acknowledgeSop = (id) => call('post', `/sops/${id}/acknowledge/`);
export const getCredentials = () => listOf('/credentials/');
export const createCredential = (p) => call('post', '/credentials/', p);
export const getExpenses = () => listOf('/expenses/');
export const createExpense = (p) => call('post', '/expenses/', p);
export const getExpenseSummary = () => call('get', '/expenses/summary/');
export const findInvoice = async (number) => { const r = await call('get', '/invoices/', undefined, { params: { invoice_number: number } }); const rows = r.success ? extractResults(r.data) : []; return rows[0] || null; };
export const refundInvoice = (id, p) => call('post', `/invoices/${id}/refund/`, p);
export const getAgents = () => listOf('/agents/');
export const saveAgent = (p) => call('post', '/agents/', p);
export const getAgentEntries = (id) => call('get', `/agents/${id}/entries/`);
export const settleAgent = (id, reference) => call('post', `/agents/${id}/settle/`, { reference });
export const importRemittance = async (client, file) => {
  const fd = new FormData(); fd.append('client', client); fd.append('file', file);
  try { const res = await apiClient.post('/b2b/payments/import/', fd, { headers: { 'Content-Type': 'multipart/form-data' } }); return { success: true, data: res.data }; }
  catch (err) { return { success: false, data: err.response?.data?.failed ? err.response.data : null, error: describeError(err) }; }
};
export const getSpecimenCustody = (id) => call('get', `/specimens/${id}/custody/`);
export const aliquotSpecimen = (id, count) => call('post', `/specimens/${id}/aliquot/`, { count });
export const storeSpecimen = (id, location, retention_days) => call('post', `/specimens/${id}/store/`, { location, retention_days });
export const disposeSpecimen = (id, reason) => call('post', `/specimens/${id}/dispose/`, { reason });
export const getStorage = () => call('get', '/specimens/storage/');
export const getTestProfit = (params) => call('get', '/reports/test-profit/', undefined, { params });
export const getTestProfitOrders = (id, params) => call('get', `/reports/test-profit/${id}/`, undefined, { params });
export const returnOrderToBench = (id, reason) => call('post', `/orders/${id}/return_to_bench/`, { reason });
export const getFinanceReport = (params) => call('get', '/reports/finance/', undefined, { params });
export const downloadDaybook = (params) => download('/reports/finance/', 'daybook.csv', { ...params, export: 'csv' });
export const deleteExpense = (id) => call('delete', `/expenses/${id}/`);
export default apiClient;
