import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Loader2, Trash2, Plus, BookOpen, Clock, Video, CheckCircle, Info } from 'lucide-react';
import api from '../api';

const ConfirmDialog = ({ message, onConfirm, onCancel }) => (
  <div className="fixed inset-0 z-50 flex items-center justify-center p-4 animate-fade-in"
    style={{ background: 'rgba(15,23,42,0.4)', backdropFilter: 'blur(4px)' }}>
    <div className="card p-6 max-w-sm w-full animate-slide-up">
      <div className="w-10 h-10 rounded-xl bg-error-container flex items-center justify-center mb-4">
        <Trash2 className="w-5 h-5 text-error" />
      </div>
      <h3 className="font-headline text-base font-semibold text-on-surface mb-1">Confirm Deletion</h3>
      <p className="text-sm text-on-surface-variant mb-5">{message}</p>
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

const TeacherDashboard = () => {
  const navigate = useNavigate();
  const [subjects, setSubjects] = useState([]);
  const [slots, setSlots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [newSubject, setNewSubject] = useState({ subject_code: '', subject_name: '' });
  const [newSlot, setNewSlot] = useState({ slot_name: '', start_time: '', end_time: '' });
  const [isCreatingSubject, setIsCreatingSubject] = useState(false);
  const [isCreatingSlot, setIsCreatingSlot] = useState(false);
  const [selectedSubject, setSelectedSubject] = useState('');
  const [selectedSlot, setSelectedSlot] = useState('');
  const [startingSession, setStartingSession] = useState(false);
  const [confirm, setConfirm] = useState(null);

  const hour = new Date().getHours();
  const greeting = hour < 12 ? 'Good Morning' : hour < 17 ? 'Good Afternoon' : 'Good Evening';

  useEffect(() => { fetchData(); }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [subjRes, slotRes] = await Promise.all([api.get('/subjects/'), api.get('/slots/')]);
      const subjectList = Array.isArray(subjRes.data.data) ? subjRes.data.data : (Array.isArray(subjRes.data) ? subjRes.data : []);
      const slotList = Array.isArray(slotRes.data.data) ? slotRes.data.data : (Array.isArray(slotRes.data) ? slotRes.data : []);
      setSubjects(subjectList);
      setSlots(slotList);
      setSelectedSubject(
        subjectList.length > 0
          ? (subjectList.find(s => s.enrollment_count > 0) || subjectList[0]).id
          : ''
      );
      setSelectedSlot(slotList.length > 0 ? slotList[0].id : '');
    } catch (err) {
      setError('Failed to load dashboard data. ' + (err.response?.data?.detail || err.message));
    } finally {
      setLoading(false);
    }
  };

  const handleCreateSubject = async (e) => {
    e.preventDefault();
    setIsCreatingSubject(true);
    try {
      await api.post('/subjects/', newSubject);
      setNewSubject({ subject_code: '', subject_name: '' });
      fetchData();
    } catch (err) { setError(err.response?.data?.detail || 'Failed to create subject'); }
    finally { setIsCreatingSubject(false); }
  };

  const handleCreateSlot = async (e) => {
    e.preventDefault();
    setIsCreatingSlot(true);
    try {
      await api.post('/slots/', newSlot);
      setNewSlot({ slot_name: '', start_time: '', end_time: '' });
      fetchData();
    } catch (err) { setError(err.response?.data?.detail || 'Failed to create slot'); }
    finally { setIsCreatingSlot(false); }
  };

  const handleConfirmedDelete = async () => {
    if (!confirm) return;
    const { type, id } = confirm;
    setConfirm(null);
    try {
      if (type === 'subject') await api.delete(`/subjects/${id}`);
      else await api.delete(`/slots/${id}`);
      fetchData();
    } catch (err) { setError(err.response?.data?.detail || 'Failed to delete'); }
  };

  const handleStartSession = async () => {
    if (!selectedSubject || !selectedSlot) return;
    setStartingSession(true);
    try {
      const res = await api.post('/attendance/sessions/start', {
        subject_id: parseInt(selectedSubject),
        slot_id: parseInt(selectedSlot),
      });
      if (res.data.success) navigate(`/live-attendance/${res.data.data.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to start session');
      setStartingSession(false);
    }
  };

  if (loading) return (
    <div className="flex items-center justify-center h-64">
      <Loader2 className="w-8 h-8 animate-spin text-primary" />
    </div>
  );

  return (
    <div className="flex flex-col gap-7 animate-fade-in">
      {confirm && (
        <ConfirmDialog
          message={`Delete "${confirm.name}"? This cannot be undone.`}
          onConfirm={handleConfirmedDelete}
          onCancel={() => setConfirm(null)}
        />
      )}

      {error && (
        <div className="px-4 py-3 rounded-lg text-sm animate-fade-in"
          style={{ background: '#fee2e2', color: '#991b1b', border: '1px solid #fca5a5' }}>
          {error}
        </div>
      )}

      {/* Header */}
      <header className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-primary mb-0.5">Instructor Console</p>
          <h1 className="font-headline text-2xl font-bold text-on-surface">{greeting}, Professor</h1>
          <p className="text-sm text-on-surface-variant mt-0.5">
            {new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}
          </p>
        </div>
        <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold"
          style={{ background: '#d1fae5', color: '#065f46', border: '1px solid #a7f3d0' }}>
          <span className="w-2 h-2 rounded-full animate-pulse" style={{ background: '#059669' }} />
          System Online
        </div>
      </header>

      {/* Stat cards */}
      <section className="grid grid-cols-3 gap-4">
        {[
          { icon: BookOpen, label: 'Subjects', value: subjects.length, color: '#4f46e5', bg: '#eef2ff' },
          { icon: Clock, label: 'Time Slots', value: slots.length, color: '#7c3aed', bg: '#ede9fe' },
          { icon: CheckCircle, label: 'Status', value: 'Ready', color: '#059669', bg: '#d1fae5' },
        ].map(({ icon: Icon, label, value, color, bg }) => (
          <div key={label} className="card p-4 flex items-center gap-3 group">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center shrink-0 transition-transform duration-200 group-hover:scale-110"
              style={{ background: bg }}>
              <Icon className="w-5 h-5" style={{ color }} />
            </div>
            <div>
              <p className="text-xs text-on-surface-variant">{label}</p>
              <p className="font-headline text-xl font-bold text-on-surface">{value}</p>
            </div>
          </div>
        ))}
      </section>

      {/* Quick Start */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 card p-6">
          <div className="flex items-center gap-2 mb-5">
            <Video className="w-5 h-5 text-primary" />
            <h2 className="font-headline text-lg font-semibold text-on-surface">Quick Start Session</h2>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Subject</label>
              <select
                value={selectedSubject}
                onChange={(e) => setSelectedSubject(e.target.value)}
                className="input-field cursor-pointer"
              >
                <option value="" disabled>Choose subject…</option>
                {subjects
                  .slice()
                  .sort((a, b) => (b.enrollment_count || 0) - (a.enrollment_count || 0))
                  .map(s => (
                    <option key={s.id} value={s.id} disabled={(s.enrollment_count || 0) === 0}>
                      {s.subject_code} — {s.subject_name} {s.enrollment_count ? `(${s.enrollment_count} enrolled)` : '(no students)'}
                    </option>
                  ))}
              </select>
              {subjects.every(s => (s.enrollment_count || 0) === 0) ? (
                <p className="text-xs text-yellow-700 mt-2">No subject currently has enrolled students. Enroll students before starting attendance.</p>
              ) : selectedSubject && subjects.find(s => s.id.toString() === selectedSubject)?.enrollment_count === 0 ? (
                <p className="text-xs text-red-600 mt-2">This subject has no enrolled students yet. No one will be marked present.</p>
              ) : null}
            </div>
            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Class Slot</label>
              <select
                value={selectedSlot}
                onChange={(e) => setSelectedSlot(e.target.value)}
                className="input-field cursor-pointer"
              >
                <option value="" disabled>Choose slot…</option>
                {slots.map(s => <option key={s.id} value={s.id}>{s.slot_name} ({String(s.start_time).substring(0, 5)}–{String(s.end_time).substring(0, 5)})</option>)}
              </select>
            </div>
          </div>
          <div className="mt-5 pt-4 flex justify-end" style={{ borderTop: '1px solid #e2e8f0' }}>
            <button
              onClick={handleStartSession}
              disabled={
                !selectedSubject || !selectedSlot || startingSession ||
                (selectedSubject && subjects.find(s => s.id.toString() === selectedSubject)?.enrollment_count === 0)
              }
              className="btn-primary py-2.5 px-7"
            >
              {startingSession ? <Loader2 className="w-4 h-4 animate-spin" /> : <><Video className="w-4 h-4" /> Launch Camera</>}
            </button>
          </div>
        </div>


      </section>

      {/* Manage Subjects & Slots */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-5 pb-6">
        {/* Subjects */}
        <div className="card overflow-hidden">
          <div className="px-5 py-3.5 flex items-center gap-2" style={{ borderBottom: '1px solid #e2e8f0' }}>
            <BookOpen className="w-4 h-4 text-primary" />
            <h2 className="font-headline text-sm font-semibold text-on-surface flex-1">Manage Subjects</h2>
            <span className="text-xs px-2 py-0.5 rounded-full font-semibold"
              style={{ background: '#eef2ff', color: '#4f46e5' }}>{subjects.length}</span>
          </div>
          <div className="p-4">
            <form onSubmit={handleCreateSubject} className="grid grid-cols-1 sm:grid-cols-[1fr_1fr_auto] gap-2 mb-4">
              <label className="block">
                <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">Code</span>
                <input type="text" placeholder="SUBJ101" required className="input-field mt-1 w-full py-1.5 text-sm"
                  value={newSubject.subject_code} onChange={e => setNewSubject({ ...newSubject, subject_code: e.target.value })} />
              </label>
              <label className="block">
                <span className="text-xs font-semibold text-on-surface-variant uppercase tracking-wider">Subject</span>
                <input type="text" placeholder="Operating Systems" required className="input-field mt-1 w-full py-1.5 text-sm"
                  value={newSubject.subject_name} onChange={e => setNewSubject({ ...newSubject, subject_name: e.target.value })} />
              </label>
              <button type="submit" disabled={isCreatingSubject} className="btn-primary px-3 py-1.5 text-sm self-end">
                {isCreatingSubject ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
              </button>
            </form>
            <div className="rounded-lg overflow-hidden" style={{ border: '1px solid #e2e8f0' }}>
              {subjects.length === 0 ? (
                <p className="py-6 text-center text-sm text-on-surface-variant">No subjects yet.</p>
              ) : (
                <ul className="divide-y divide-outline-variant">
                  {subjects.map(s => (
                    <li key={s.id} className="flex items-center justify-between px-3 py-2.5 hover:bg-surface-container transition-colors">
                      <div>
                        <div className="text-sm font-medium text-on-surface">{s.subject_name}</div>
                        <div className="text-xs text-primary font-mono">{s.subject_code}</div>
                      </div>
                      <button onClick={() => setConfirm({ type: 'subject', id: s.id, name: s.subject_name })}
                        className="btn-danger-ghost text-xs py-1 px-3 ml-3">
                        <Trash2 className="w-3.5 h-3.5" /> Delete
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>

        {/* Slots */}
        <div className="card overflow-hidden">
          <div className="px-5 py-3.5 flex items-center gap-2" style={{ borderBottom: '1px solid #e2e8f0' }}>
            <Clock className="w-4 h-4 text-secondary" />
            <h2 className="font-headline text-sm font-semibold text-on-surface flex-1">Manage Time Slots</h2>
            <span className="text-xs px-2 py-0.5 rounded-full font-semibold"
              style={{ background: '#ede9fe', color: '#7c3aed' }}>{slots.length}</span>
          </div>
          <div className="p-4">
            <form onSubmit={handleCreateSlot} className="flex gap-2 mb-4 flex-wrap">
              <input type="text" placeholder="Period" required className="input-field flex-1 min-w-24 py-1.5 text-sm"
                value={newSlot.slot_name} onChange={e => setNewSlot({ ...newSlot, slot_name: e.target.value })} />
              <input type="time" required className="input-field w-28 py-1.5 text-sm"
                value={newSlot.start_time} onChange={e => setNewSlot({ ...newSlot, start_time: e.target.value })} />
              <input type="time" required className="input-field w-28 py-1.5 text-sm"
                value={newSlot.end_time} onChange={e => setNewSlot({ ...newSlot, end_time: e.target.value })} />
              <button type="submit" disabled={isCreatingSlot} className="btn-primary px-3 py-1.5 text-sm">
                {isCreatingSlot ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
              </button>
            </form>
            <div className="rounded-lg overflow-hidden" style={{ border: '1px solid #e2e8f0' }}>
              {slots.length === 0 ? (
                <p className="py-6 text-center text-sm text-on-surface-variant">No slots yet.</p>
              ) : (
                <ul className="divide-y divide-outline-variant">
                  {slots.map(slot => (
                    <li key={slot.id} className="flex items-center justify-between px-3 py-2.5 hover:bg-surface-container group transition-colors">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-on-surface">{slot.slot_name}</span>
                        <span className="text-xs px-1.5 py-0.5 rounded font-mono"
                          style={{ background: '#ede9fe', color: '#7c3aed' }}>
                          {String(slot.start_time).substring(0, 5)}–{String(slot.end_time).substring(0, 5)}
                        </span>
                      </div>
                      <button onClick={() => setConfirm({ type: 'slot', id: slot.id, name: slot.slot_name })}
                        className="btn-danger-ghost opacity-0 group-hover:opacity-100 transition-opacity">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default TeacherDashboard;
