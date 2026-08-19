import React, { useState, useEffect, useRef } from 'react';
import { Loader2, Camera, CheckCircle, X, StopCircle, Trash2, Plus, Search, UserPlus } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import api from '../api';

const ConfirmDialog = ({ student, onConfirm, onCancel }) => (
  <div className="fixed inset-0 z-50 flex items-center justify-center p-4 animate-fade-in"
    style={{ background: 'rgba(15,23,42,0.4)', backdropFilter: 'blur(4px)' }}>
    <div className="card p-6 max-w-sm w-full animate-slide-up">
      <div className="w-10 h-10 rounded-xl bg-error-container flex items-center justify-center mb-4">
        <Trash2 className="w-5 h-5 text-error" />
      </div>
      <h3 className="font-headline text-base font-semibold text-on-surface mb-1">Delete Student</h3>
      <p className="text-sm text-on-surface-variant mb-1">Permanently delete:</p>
      <p className="font-semibold text-on-surface mb-3">{student.name}</p>
      <p className="text-xs text-on-surface-variant mb-5 px-3 py-2 rounded-lg"
        style={{ background: '#fef3c7', border: '1px solid #fde68a' }}>
        ⚠ All face encoding data will also be erased.
      </p>
      <div className="flex gap-2">
        <button onClick={onCancel} className="btn-ghost flex-1 border border-outline py-2 text-sm rounded-lg">Cancel</button>
        <button onClick={onConfirm}
          className="flex-1 py-2 text-sm font-semibold rounded-lg transition-all duration-150 active:scale-95"
          style={{ background: '#fee2e2', color: '#dc2626', border: '1px solid #fca5a5' }}>
          Delete
        </button>
      </div>
    </div>
  </div>
);

const StudentManagement = () => {
  const navigate = useNavigate();
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [newStudent, setNewStudent] = useState({ name: '', registration_number: '', email: '', subject_ids: [] });
  const [isAdding, setIsAdding] = useState(false);
  const [subjects, setSubjects] = useState([]);
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [cameraSource, setCameraSource] = useState('0');
  const [captureState, setCaptureState] = useState({ status: 'idle', count: 0, total: 30, message: '' });
  const [deleteTarget, setDeleteTarget] = useState(null);
  const eventSourceRef = useRef(null);

  useEffect(() => {
    fetchStudents();
    fetchSubjects();
    return () => stopCaptureStream();
  }, []);

  const fetchSubjects = async () => {
    try { const r = await api.get('/subjects/'); setSubjects(r.data.data); }
    catch (e) { console.error(e); }
  };

  const fetchStudents = async () => {
    try { const r = await api.get('/students/'); setStudents(r.data.data); }
    catch (e) { setError('Failed to load students.'); }
    finally { setLoading(false); }
  };

  const handleAddStudent = async (e) => {
    e.preventDefault();
    setError('');
    setIsAdding(true);
    try {
      const res = await api.post('/students/', newStudent);
      if (res.data.success) {
        setNewStudent({ name: '', registration_number: '', email: '', subject_ids: [] });
        setShowForm(false);
        fetchStudents();
        setSelectedStudent(res.data.data);
        setIsCameraActive(true);
        setCaptureState({ status: 'idle', count: 0, total: 30, message: '' });
      }
    } catch (e) { setError(e.response?.data?.detail || 'Failed to add student'); }
    finally { setIsAdding(false); }
  };

  const handleDeleteStudent = async () => {
    if (!deleteTarget) return;
    try { await api.delete(`/students/${deleteTarget.id}`); fetchStudents(); }
    catch (e) { setError(e.response?.data?.detail || 'Failed to delete student'); }
    finally { setDeleteTarget(null); }
  };

  const startCapture = async () => {
    try {
      await api.post(`/students/${selectedStudent.id}/capture/start`, { camera_source: cameraSource });
      stopCaptureStream();
      eventSourceRef.current = new EventSource(`http://localhost:8000/api/students/${selectedStudent.id}/capture/stream`);
      eventSourceRef.current.onmessage = (ev) => {
        const data = JSON.parse(ev.data);
        setCaptureState(data);
        if (['completed', 'error', 'timeout', 'aborted'].includes(data.status)) {
          stopCaptureStream();
          if (data.status === 'completed') fetchStudents();
        }
      };
    } catch (e) { alert('Failed to start capture: ' + (e.response?.data?.detail || e.message)); }
  };

  const stopCaptureStream = () => {
    if (eventSourceRef.current) { eventSourceRef.current.close(); eventSourceRef.current = null; }
  };

  const abortCapture = async () => {
    try { if (selectedStudent) await api.post(`/students/${selectedStudent.id}/capture/stop`); }
    catch (e) { console.error(e); }
    finally { stopCaptureStream(); setIsCameraActive(false); }
  };

  const closeCamera = () => {
    if (captureState.status === 'running') abortCapture();
    else setIsCameraActive(false);
  };

  const filtered = students.filter(s =>
    s.name.toLowerCase().includes(search.toLowerCase()) ||
    s.registration_number.toLowerCase().includes(search.toLowerCase())
  );

  const EncodingBadge = ({ count }) => {
    if (count >= 30) return <span className="badge-success"><CheckCircle className="w-3 h-3" />{count} Frames</span>;
    if (count > 0) return <span className="badge-warn">Partial ({count})</span>;
    return <span className="badge-danger">No Data</span>;
  };

  return (
    <div className="flex flex-col gap-6 animate-fade-in">
      {deleteTarget && (
        <ConfirmDialog student={deleteTarget} onConfirm={handleDeleteStudent} onCancel={() => setDeleteTarget(null)} />
      )}

      {/* Header */}
      <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-primary mb-0.5">Biometric Enrollment</p>
          <h1 className="font-headline text-2xl font-bold text-on-surface">Student Management</h1>
          <p className="text-sm text-on-surface-variant mt-0.5">Register students and capture face data for AI recognition</p>
        </div>
        <button onClick={() => setShowForm(!showForm)} className="btn-primary py-2.5 px-5 self-start sm:self-auto">
          <UserPlus className="w-4 h-4" />
          {showForm ? 'Cancel' : 'Register Student'}
        </button>
      </header>

      {error && (
        <div className="px-4 py-3 rounded-lg text-sm animate-fade-in"
          style={{ background: '#fee2e2', color: '#991b1b', border: '1px solid #fca5a5' }}>
          {error}
        </div>
      )}

      {/* Add Student Form */}
      {showForm && (
        <div className="card p-5 animate-slide-up">
          <div className="flex items-center gap-2 mb-4">
            <UserPlus className="w-4 h-4 text-primary" />
            <h2 className="font-headline text-base font-semibold text-on-surface">New Student Registration</h2>
          </div>
          <form onSubmit={handleAddStudent} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Full Name</label>
              <input type="text" required className="input-field" placeholder="Student full name"
                value={newStudent.name} onChange={e => setNewStudent({ ...newStudent, name: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Registration No.</label>
              <input type="text" required className="input-field" placeholder="e.g. MGP25MCA-048"
                value={newStudent.registration_number} onChange={e => setNewStudent({ ...newStudent, registration_number: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Email</label>
              <input type="email" required className="input-field" placeholder="student@college.edu"
                value={newStudent.email} onChange={e => setNewStudent({ ...newStudent, email: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Enroll in Subjects</label>
              <div className="rounded-lg p-3 max-h-28 overflow-y-auto space-y-1.5"
                style={{ border: '1px solid #e2e8f0', background: '#f8fafc' }}>
                {subjects.length === 0
                  ? <p className="text-xs text-on-surface-variant italic">No subjects available</p>
                  : subjects.map(s => (
                    <label key={s.id} className="flex items-center gap-2 cursor-pointer">
                      <input type="checkbox" className="accent-primary rounded"
                        checked={newStudent.subject_ids.includes(s.id)}
                        onChange={(e) => setNewStudent({
                          ...newStudent,
                          subject_ids: e.target.checked
                            ? [...newStudent.subject_ids, s.id]
                            : newStudent.subject_ids.filter(id => id !== s.id)
                        })} />
                      <span className="text-sm text-on-surface-variant">{s.subject_name} <span className="text-primary text-xs">({s.subject_code})</span></span>
                    </label>
                  ))}
              </div>
            </div>
            <div className="md:col-span-2 flex justify-end">
              <button type="submit" disabled={isAdding} className="btn-primary py-2.5 px-8">
                {isAdding ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Plus className="w-4 h-4" /> Register & Capture</>}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Student Table */}
      <div className="card overflow-hidden">
        <div className="px-5 py-3.5 flex items-center justify-between gap-4 flex-wrap"
          style={{ borderBottom: '1px solid #e2e8f0' }}>
          <div className="flex items-center gap-2">
            <h2 className="font-headline text-sm font-semibold text-on-surface">Enrolled Students</h2>
            <span className="text-xs px-2 py-0.5 rounded-full font-semibold"
              style={{ background: '#eef2ff', color: '#4f46e5' }}>{students.length}</span>
          </div>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-on-surface-variant" />
            <input type="text" placeholder="Search name or reg no…" className="input-field pl-9 py-1.5 text-sm w-56"
              value={search} onChange={e => setSearch(e.target.value)} />
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-14">
            <Loader2 className="w-7 h-7 animate-spin text-primary" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="py-14 text-center">
            <div className="w-12 h-12 rounded-xl bg-surface-container flex items-center justify-center mx-auto mb-3">
              <Search className="w-5 h-5 text-on-surface-variant" />
            </div>
            <p className="text-sm text-on-surface-variant">
              {students.length === 0 ? 'No students yet. Register one above.' : 'No matches found.'}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left min-w-[640px]">
              <thead>
                <tr style={{ background: '#f8fafc', borderBottom: '1px solid #e2e8f0' }}>
                  {['Reg No.', 'Name', 'Email', 'Face Data', 'Actions'].map(h => (
                    <th key={h} className="px-5 py-3 text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {filtered.map((student, i) => (
                  <tr key={student.id} className="group transition-colors hover:bg-surface-container"
                    style={{ borderBottom: '1px solid #f1f5f9' }}>
                    <td className="px-5 py-3 font-mono text-xs text-primary">{student.registration_number}</td>
                    <td className="px-5 py-3 text-sm font-semibold text-on-surface">{student.name}</td>
                    <td className="px-5 py-3 text-xs text-on-surface-variant">{student.email}</td>
                    <td className="px-5 py-3"><EncodingBadge count={student.encoding_count || 0} /></td>
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-1.5 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button
                          onClick={() => { setSelectedStudent(student); setIsCameraActive(true); setCaptureState({ status: 'idle', count: 0, total: 30, message: '' }); }}
                          className="btn-secondary text-xs py-1 px-2.5">
                          <Camera className="w-3 h-3" /> Capture
                        </button>
                        <button onClick={() => navigate(`/students/${student.id}/add-data`)}
                          className="btn-ghost text-xs py-1 px-2.5 border border-outline">
                          + More
                        </button>
                        <button onClick={() => setDeleteTarget(student)} className="btn-danger-ghost">
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Camera Modal */}
      {isCameraActive && selectedStudent && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 animate-fade-in"
          style={{ background: 'rgba(15,23,42,0.5)', backdropFilter: 'blur(6px)' }}>
          <div className="card max-w-xl w-full overflow-hidden animate-slide-up">
            <div className="flex items-center justify-between px-5 py-4" style={{ borderBottom: '1px solid #e2e8f0' }}>
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 rounded-lg bg-primary-container flex items-center justify-center">
                  <Camera className="w-4 h-4 text-primary" />
                </div>
                <div>
                  <div className="text-sm font-semibold text-on-surface">Face Capture</div>
                  <div className="text-xs text-on-surface-variant">{selectedStudent.name}</div>
                </div>
              </div>
              <button onClick={closeCamera} className="btn-ghost p-1.5">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-5 space-y-4">
              {captureState.status === 'completed' ? (
                <div className="text-center py-8 animate-slide-up">
                  <div className="w-14 h-14 rounded-full bg-tertiary-container flex items-center justify-center mx-auto mb-3">
                    <CheckCircle className="w-7 h-7 text-tertiary" />
                  </div>
                  <h2 className="font-headline text-lg font-semibold text-on-surface mb-1">Dataset Captured!</h2>
                  <p className="text-sm text-on-surface-variant mb-5">
                    {captureState.total} face frames saved for <strong>{selectedStudent.name}</strong>
                  </p>
                  <button onClick={closeCamera} className="btn-primary px-8 py-2.5">Done</button>
                </div>
              ) : (
                <>
                  {captureState.status === 'idle' && (
                    <div>
                      <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Camera Source</label>
                      <input type="text" className="input-field"
                        value={cameraSource} onChange={e => setCameraSource(e.target.value)}
                        placeholder="'0' for webcam  |  http://ip:port/video for IP cam" />
                      <p className="text-xs text-on-surface-variant mt-1.5">The backend server will access this camera directly.</p>
                    </div>
                  )}

                  {captureState.status === 'running' && (
                    <div className="aspect-video rounded-lg overflow-hidden relative bg-slate-900">
                      <img src={`http://localhost:8000/api/students/${selectedStudent.id}/capture/video`}
                        alt="Live Feed" className="w-full h-full object-contain"
                        onError={e => { e.target.style.display = 'none'; }} />
                      <div className="absolute top-2 left-2 flex items-center gap-1.5 px-2.5 py-1 rounded-full"
                        style={{ background: 'rgba(0,0,0,0.7)' }}>
                        <span className="w-2 h-2 rounded-full bg-red-500" style={{ animation: 'pulse 1.5s infinite' }} />
                        <span className="text-xs font-bold text-white">LIVE</span>
                      </div>
                    </div>
                  )}

                  {/* Progress */}
                  <div className="rounded-lg p-4" style={{ background: '#f8fafc', border: '1px solid #e2e8f0' }}>
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-medium text-on-surface-variant">Capture Progress</span>
                      <span className="font-headline font-bold text-primary text-sm">{captureState.count} / {captureState.total}</span>
                    </div>
                    <div className="h-2 rounded-full bg-surface-container-high overflow-hidden">
                      <div className="h-full rounded-full transition-all duration-500 bg-primary"
                        style={{ width: `${(captureState.count / captureState.total) * 100}%` }} />
                    </div>
                    {captureState.message && (
                      <p className="text-xs text-on-surface-variant mt-2 text-center">{captureState.message}</p>
                    )}
                  </div>

                  <div className="flex justify-center">
                    {captureState.status === 'idle' ? (
                      <button onClick={startCapture} className="btn-primary px-8 py-2.5">
                        <Camera className="w-4 h-4" /> Start Auto-Capture
                      </button>
                    ) : (
                      <button onClick={abortCapture}
                        className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg text-sm font-semibold transition-all duration-150 active:scale-95"
                        style={{ background: '#fee2e2', color: '#dc2626', border: '1px solid #fca5a5' }}>
                        <StopCircle className="w-4 h-4" /> Stop Capture
                      </button>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default StudentManagement;
