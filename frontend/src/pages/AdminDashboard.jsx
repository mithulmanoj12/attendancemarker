import React, { useState, useEffect, useContext } from 'react';
import { ShieldAlert, Users, Plus, Trash2, Loader2, BookOpen } from 'lucide-react';
import api from '../api';
import { AuthContext } from '../context/AuthContext';

const AdminDashboard = () => {
  const { user } = useContext(AuthContext);
  const [teachers, setTeachers] = useState([]);
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // New Teacher form
  const [newTeacher, setNewTeacher] = useState({ name: '', email: '', password: '' });
  const [isAdding, setIsAdding] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [teacherRes, studentRes] = await Promise.all([
        api.get('/admin/teachers'),
        api.get('/admin/students')
      ]);
      setTeachers(teacherRes.data.data);
      setStudents(studentRes.data.data);
    } catch (err) {
      console.error(err);
      setError('Failed to fetch data.');
    } finally {
      setLoading(false);
    }
  };

  const handleAddTeacher = async (e) => {
    e.preventDefault();
    setError('');
    setIsAdding(true);
    try {
      await api.post('/admin/teachers', newTeacher);
      setNewTeacher({ name: '', email: '', password: '' });
      fetchData();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to add teacher');
    } finally {
      setIsAdding(false);
    }
  };

  const handleDeleteTeacher = async (id) => {
    if (!window.confirm("Are you sure you want to delete this teacher?")) return;
    try {
      await api.delete(`/admin/teachers/${id}`);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete teacher');
    }
  };

  const handleDeleteStudent = async (id) => {
    if (!window.confirm("Are you sure you want to delete this student and all their data?")) return;
    try {
      await api.delete(`/admin/students/${id}`);
      fetchData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete student');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <ShieldAlert className="w-8 h-8 text-primary" />
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Admin Console</h1>
          <p className="text-slate-600">Manage teachers and overall project data.</p>
        </div>
      </div>

      {error && <div className="bg-red-50 text-red-600 p-4 rounded-md">{error}</div>}

      <div className="grid md:grid-cols-2 gap-8">
        
        {/* Manage Teachers Section */}
        <div className="space-y-6">
          
          <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
            <h3 className="font-bold text-slate-800 flex items-center mb-4">
              <Plus className="w-5 h-5 mr-2 text-primary" /> Add Teacher
            </h3>
            <form onSubmit={handleAddTeacher} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Name</label>
                <input 
                  type="text" required
                  className="w-full px-3 py-2 border border-slate-300 rounded focus:ring-primary focus:border-primary"
                  value={newTeacher.name} onChange={e => setNewTeacher({...newTeacher, name: e.target.value})}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Email</label>
                <input 
                  type="email" required
                  className="w-full px-3 py-2 border border-slate-300 rounded focus:ring-primary focus:border-primary"
                  value={newTeacher.email} onChange={e => setNewTeacher({...newTeacher, email: e.target.value})}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Password</label>
                <input 
                  type="password" required
                  className="w-full px-3 py-2 border border-slate-300 rounded focus:ring-primary focus:border-primary"
                  value={newTeacher.password} onChange={e => setNewTeacher({...newTeacher, password: e.target.value})}
                />
              </div>
              <button 
                type="submit" disabled={isAdding}
                className="w-full bg-primary hover:bg-primary-dark text-white py-2 rounded-md font-medium flex items-center justify-center disabled:opacity-50"
              >
                {isAdding ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Create Teacher'}
              </button>
            </form>
          </div>

          <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
            <h3 className="font-bold text-slate-800 flex items-center mb-4">
              <Users className="w-5 h-5 mr-2 text-primary" /> Teachers List
            </h3>
            {loading ? <p className="text-slate-500">Loading...</p> : (
              <ul className="divide-y divide-slate-100">
                {teachers.map(t => (
                  <li key={t.id} className="py-3 flex justify-between items-center">
                    <div>
                      <p className="font-medium text-slate-800">{t.name}</p>
                      <p className="text-xs text-slate-500">{t.email}</p>
                    </div>
                    {user.email !== t.email && (
                      <button 
                        onClick={() => handleDeleteTeacher(t.id)}
                        className="p-2 text-red-500 hover:bg-red-50 rounded"
                        title="Delete Teacher"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
          
        </div>

        {/* Manage Students Section */}
        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
          <h3 className="font-bold text-slate-800 flex items-center mb-4">
            <BookOpen className="w-5 h-5 mr-2 text-primary" /> Global Student Data
          </h3>
          <p className="text-sm text-slate-500 mb-4">View and delete students globally across the system.</p>
          
          {loading ? <p className="text-slate-500">Loading...</p> : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500">
                    <th className="pb-2">Reg No</th>
                    <th className="pb-2">Name</th>
                    <th className="pb-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {students.map(s => (
                    <tr key={s.id}>
                      <td className="py-2 font-mono text-slate-600">{s.registration_number}</td>
                      <td className="py-2 font-medium text-slate-800">{s.name}</td>
                      <td className="py-2 text-right">
                        <button 
                          onClick={() => handleDeleteStudent(s.id)}
                          className="p-1.5 text-red-500 hover:bg-red-50 rounded"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                  {students.length === 0 && (
                    <tr><td colSpan="3" className="text-center py-4 text-slate-500">No students found.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>

      </div>
    </div>
  );
};

export default AdminDashboard;
