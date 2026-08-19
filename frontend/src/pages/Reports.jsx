import React, { useState, useEffect } from 'react';
import { Calendar, Download, Search, CheckCircle2, XCircle } from 'lucide-react';
import api from '../api';

const Reports = () => {
  const [sessions, setSessions] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);
  
  // Filters
  const [filterSubject, setFilterSubject] = useState('');
  const [filterDate, setFilterDate] = useState('');

  // Selected session details
  const [selectedSession, setSelectedSession] = useState(null);
  const [records, setRecords] = useState([]);
  const [recordsLoading, setRecordsLoading] = useState(false);

  // Export
  const [exportStartDate, setExportStartDate] = useState('');
  const [exportEndDate, setExportEndDate] = useState('');

  useEffect(() => {
    fetchInitialData();
  }, []);

  useEffect(() => {
    fetchSessions();
  }, [filterSubject, filterDate]);

  const fetchInitialData = async () => {
    try {
      const res = await api.get('/subjects/');
      setSubjects(res.data.data);
      // Set default export dates (current month)
      const now = new Date();
      const firstDay = new Date(now.getFullYear(), now.getMonth(), 1).toISOString().split('T')[0];
      const lastDay = new Date(now.getFullYear(), now.getMonth() + 1, 0).toISOString().split('T')[0];
      setExportStartDate(firstDay);
      setExportEndDate(lastDay);
    } catch (err) {
      console.error(err);
    }
  };

  const fetchSessions = async () => {
    setLoading(true);
    try {
      let url = '/attendance/sessions?';
      if (filterSubject) url += `subject_id=${filterSubject}&`;
      if (filterDate) url += `date=${filterDate}&`;
      
      const res = await api.get(url);
      setSessions(res.data.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const viewSessionRecords = async (session) => {
    setSelectedSession(session);
    setRecordsLoading(true);
    try {
      const res = await api.get(`/attendance/sessions/${session.id}/records`);
      setRecords(res.data.data);
    } catch (err) {
      console.error(err);
    } finally {
      setRecordsLoading(false);
    }
  };

  const toggleAttendanceStatus = async (recordId, currentStatus) => {
    const newStatus = currentStatus === 'present' ? 'absent' : 'present';
    try {
      await api.put(`/attendance/records/${recordId}`, { status: newStatus });
      // Update local state
      setRecords(records.map(r => r.id === recordId ? { ...r, status: newStatus } : r));
    } catch (err) {
      alert('Failed to update record');
    }
  };

  const handleExport = () => {
    if (!filterSubject) {
      alert('Please select a subject to export records.');
      return;
    }
    
    // Trigger download by opening the backend endpoint directly with token
    const token = localStorage.getItem('access_token');
    const url = `http://localhost:8000/api/attendance/export?subject_id=${filterSubject}&start_date=${exportStartDate}&end_date=${exportEndDate}&token=${token}`;
    
    // Creating a temporary anchor to trigger download
    const a = document.createElement('a');
    a.href = url;
    a.download = 'export.xlsx';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-end gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Attendance Reports</h1>
          <p className="text-slate-600">View past sessions and export data to Excel.</p>
        </div>

        <div className="bg-white p-3 rounded-lg border border-slate-200 shadow-sm flex flex-col sm:flex-row items-center gap-3">
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-slate-700">Export:</span>
            <input 
              type="date" className="text-sm border border-slate-300 rounded px-2 py-1"
              value={exportStartDate} onChange={e => setExportStartDate(e.target.value)}
            />
            <span className="text-slate-500">to</span>
            <input 
              type="date" className="text-sm border border-slate-300 rounded px-2 py-1"
              value={exportEndDate} onChange={e => setExportEndDate(e.target.value)}
            />
          </div>
          <button 
            onClick={handleExport}
            className="bg-green-600 hover:bg-green-700 text-white px-4 py-1.5 rounded-md text-sm font-medium flex items-center transition-colors"
          >
            <Download className="w-4 h-4 mr-2" />
            Excel Export
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Sessions List */}
        <div className="lg:col-span-1 bg-white rounded-xl shadow-sm border border-slate-200 flex flex-col h-[600px]">
          <div className="p-4 border-b border-slate-200">
            <h2 className="font-bold text-slate-800 mb-4">Past Sessions</h2>
            <div className="space-y-3">
              <select 
                className="w-full text-sm border border-slate-300 rounded-md px-3 py-2"
                value={filterSubject} onChange={e => setFilterSubject(e.target.value)}
              >
                <option value="">All Subjects</option>
                {subjects.map(s => <option key={s.id} value={s.id}>{s.subject_code} - {s.subject_name}</option>)}
              </select>
              <div className="relative">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
                <input 
                  type="date" 
                  className="w-full text-sm border border-slate-300 rounded-md pl-9 pr-3 py-2"
                  value={filterDate} onChange={e => setFilterDate(e.target.value)}
                />
              </div>
            </div>
          </div>
          
          <div className="flex-1 overflow-y-auto p-2">
            {loading ? (
              <p className="text-center text-slate-500 py-8">Loading sessions...</p>
            ) : sessions.length === 0 ? (
              <p className="text-center text-slate-500 py-8">No sessions found.</p>
            ) : (
              <div className="space-y-2">
                {sessions.map(session => {
                  const subj = subjects.find(s => s.id === session.subject_id);
                  const isSelected = selectedSession?.id === session.id;
                  return (
                    <div 
                      key={session.id}
                      onClick={() => viewSessionRecords(session)}
                      className={`p-3 rounded-lg cursor-pointer transition-colors border ${
                        isSelected ? 'bg-blue-50 border-blue-200' : 'hover:bg-slate-50 border-transparent'
                      }`}
                    >
                      <div className="flex justify-between items-start mb-1">
                        <span className="font-medium text-slate-800">{subj?.subject_code || 'Subject'}</span>
                        <span className={`text-xs px-2 py-0.5 rounded-full ${session.is_active ? 'bg-red-100 text-red-700' : 'bg-slate-100 text-slate-600'}`}>
                          {session.is_active ? 'Active' : 'Ended'}
                        </span>
                      </div>
                      <div className="flex items-center text-xs text-slate-500">
                        <Calendar className="w-3 h-3 mr-1" /> {session.session_date}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Records Detail */}
        <div className="lg:col-span-2 bg-white rounded-xl shadow-sm border border-slate-200 h-[600px] flex flex-col">
          {!selectedSession ? (
            <div className="flex-1 flex items-center justify-center text-slate-400">
              Select a session to view records
            </div>
          ) : (
            <>
              <div className="p-4 border-b border-slate-200 bg-slate-50 flex justify-between items-center">
                <div>
                  <h2 className="font-bold text-slate-800">
                    Session Records ({selectedSession.session_date})
                  </h2>
                  <p className="text-xs text-slate-500 mt-1">
                    Click on a student's status badge to manually override.
                  </p>
                </div>
                <div className="text-sm font-medium bg-white px-3 py-1 rounded border border-slate-200">
                  Total: {records.length} | Present: {records.filter(r => r.status === 'present').length}
                </div>
              </div>
              
              <div className="flex-1 overflow-y-auto">
                {recordsLoading ? (
                  <p className="text-center text-slate-500 py-8">Loading records...</p>
                ) : (
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="bg-white border-b border-slate-200 sticky top-0">
                        <th className="p-4 text-xs font-semibold text-slate-500 uppercase tracking-wider">Student Name</th>
                        <th className="p-4 text-xs font-semibold text-slate-500 uppercase tracking-wider">Reg No</th>
                        <th className="p-4 text-xs font-semibold text-slate-500 uppercase tracking-wider">Status</th>
                        <th className="p-4 text-xs font-semibold text-slate-500 uppercase tracking-wider text-right">Confidence</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 bg-white">
                      {records.map(record => (
                        <tr key={record.id} className="hover:bg-slate-50">
                          <td className="p-4 font-medium text-slate-800">{record.student_name}</td>
                          <td className="p-4 text-slate-600 font-mono text-sm">{record.registration_number}</td>
                          <td className="p-4">
                            <button
                              onClick={() => toggleAttendanceStatus(record.id, record.status)}
                              className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium transition-colors ${
                                record.status === 'present' 
                                  ? 'bg-green-100 text-green-800 hover:bg-green-200' 
                                  : 'bg-red-100 text-red-800 hover:bg-red-200'
                              }`}
                            >
                              {record.status === 'present' ? (
                                <><CheckCircle2 className="w-3 h-3 mr-1" /> Present</>
                              ) : (
                                <><XCircle className="w-3 h-3 mr-1" /> Absent</>
                              )}
                            </button>
                          </td>
                          <td className="p-4 text-right text-sm text-slate-500">
                            {record.confidence ? `${record.confidence}%` : '-'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default Reports;
