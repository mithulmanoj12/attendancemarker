import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Camera, ArrowLeft, Loader2, StopCircle, CheckCircle } from 'lucide-react';
import api from '../api';

const AddStudentData = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  
  const [student, setStudent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  
  const [cameraSource, setCameraSource] = useState('0');
  const [captureState, setCaptureState] = useState({ status: 'idle', count: 0, elapsed: 0, message: '' });
  const eventSourceRef = useRef(null);

  useEffect(() => {
    fetchStudent();
    return stopCaptureStream;
  }, [id]);

  const fetchStudent = async () => {
    try {
      // In a real app we'd have a GET /students/:id, but we can filter from all
      const res = await api.get('/students/');
      const found = res.data.data.find(s => s.id === parseInt(id));
      if (found) {
        setStudent(found);
      } else {
        setError('Student not found');
      }
    } catch (err) {
      setError('Failed to load student details.');
    } finally {
      setLoading(false);
    }
  };

  const startExtendedCapture = async () => {
    try {
      await api.post(`/students/${id}/add-data/start`, { camera_source: cameraSource });
      
      stopCaptureStream();
      eventSourceRef.current = new EventSource(`http://localhost:8000/api/students/${id}/add-data/stream`);
      
      eventSourceRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data);
        setCaptureState(data);
        
        if (['completed', 'error', 'stopped'].includes(data.status)) {
          stopCaptureStream();
          if (data.status === 'completed' || data.status === 'stopped') {
            fetchStudent();
            // Auto-navigate back to Students page after a brief delay
            setTimeout(() => {
              navigate('/students');
            }, 2000);
          }
        }
      };
    } catch (err) {
      alert('Failed to start extended capture: ' + (err.response?.data?.detail || err.message));
    }
  };

  const stopCaptureStream = () => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
  };

  const abortCapture = async () => {
    await api.post(`/students/${id}/add-data/stop`);
    stopCaptureStream();
  };

  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return `${m}:${s.toString().padStart(2, '0')}`;
  };

  if (loading) return <div className="p-12 text-center"><Loader2 className="w-8 h-8 animate-spin mx-auto text-primary" /></div>;
  if (error || !student) return <div className="p-12 text-center text-red-600">{error}</div>;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center space-x-4">
        <button 
          onClick={() => navigate('/students')}
          className="p-2 bg-white border border-slate-200 rounded hover:bg-slate-50 text-slate-600"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Add More Data: {student.name}</h1>
          <p className="text-slate-600">Reg No: {student.registration_number} • Current Encodings: {student.encoding_count}</p>
        </div>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden">
        <div className="p-6 border-b border-slate-200 bg-slate-50">
          <h2 className="text-lg font-bold text-slate-800 mb-2">Extended 10-Minute Recording Session</h2>
          <p className="text-slate-600 text-sm">
            This session will record the student for up to 10 minutes and extract 2 frames per second. 
            You can stop the session early at any time, and all collected encodings will be saved automatically.
          </p>
        </div>

        <div className="p-6 space-y-6">
          {captureState.status === 'completed' ? (
            <div className="text-center py-12">
              <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <CheckCircle className="w-8 h-8 text-green-600" />
              </div>
              <h2 className="text-2xl font-bold text-slate-800 mb-2">Session Complete</h2>
              <p className="text-slate-600 text-lg mb-6">
                {captureState.message}
              </p>
              <button 
                onClick={() => setCaptureState({ status: 'idle', count: 0, elapsed: 0, message: '' })}
                className="bg-primary hover:bg-primary-dark text-white px-6 py-2 rounded-md font-medium"
              >
                Start Another Session
              </button>
            </div>
          ) : (
            <>
              {captureState.status === 'idle' && (
                <div className="max-w-md mx-auto">
                  <label className="block text-sm font-medium text-slate-700 mb-2">Camera Source</label>
                  <input 
                    type="text" 
                    value={cameraSource} 
                    onChange={e => setCameraSource(e.target.value)}
                    placeholder="'0' for Webcam, or 'http://ip:port/video' for IP Camera"
                    className="w-full px-4 py-3 border border-slate-300 rounded-md focus:ring-primary focus:border-primary mb-6"
                  />
                  <button 
                    onClick={startExtendedCapture}
                    className="w-full bg-primary hover:bg-primary-dark text-white py-3 rounded-md font-medium shadow-md transition-transform active:scale-95 flex items-center justify-center text-lg"
                  >
                    <Camera className="w-6 h-6 mr-2" /> Start Recording
                  </button>
                </div>
              )}

              {captureState.status === 'running' && (
                <div className="space-y-6">
                  <div className="aspect-video bg-slate-900 rounded-xl overflow-hidden relative shadow-inner max-w-2xl mx-auto border-4 border-slate-800">
                    <img 
                      src={`http://localhost:8000/api/students/${id}/capture/video`}
                      alt="Live Backend Feed"
                      className="w-full h-full object-contain"
                      onError={(e) => { e.target.style.display = 'none'; }}
                    />
                    
                    {/* Recording Indicator overlay */}
                    <div className="absolute top-4 right-4 bg-black/60 px-3 py-1.5 rounded-full flex items-center backdrop-blur-sm border border-white/10">
                      <div className="w-3 h-3 bg-red-500 rounded-full animate-pulse mr-2"></div>
                      <span className="text-white font-mono text-sm">{formatTime(captureState.elapsed)} / 10:00</span>
                    </div>
                  </div>

                  <div className="max-w-2xl mx-auto bg-slate-50 p-6 rounded-xl border border-slate-200 text-center">
                    <div className="grid grid-cols-2 gap-4 mb-6">
                      <div className="bg-white p-4 rounded-lg shadow-sm border border-slate-100">
                        <div className="text-sm text-slate-500 font-medium mb-1">Time Elapsed</div>
                        <div className="text-3xl font-mono text-slate-800">{formatTime(captureState.elapsed)}</div>
                      </div>
                      <div className="bg-white p-4 rounded-lg shadow-sm border border-slate-100">
                        <div className="text-sm text-slate-500 font-medium mb-1">Frames Extracted</div>
                        <div className="text-3xl font-bold text-primary">{captureState.count}</div>
                      </div>
                    </div>
                    
                    <p className="text-slate-600 mb-6 font-medium bg-white p-3 rounded-md border border-slate-200 inline-block">
                      Status: {captureState.message}
                    </p>

                    <div>
                      <button 
                        onClick={abortCapture}
                        className="bg-red-100 hover:bg-red-200 text-red-700 px-8 py-3 rounded-full font-bold transition-colors flex items-center mx-auto"
                      >
                        <StopCircle className="w-6 h-6 mr-2" /> Stop Early & Save
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default AddStudentData;
