import React, { useEffect, useRef, useState, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { StopCircle, UserCheck, Users, Loader2 } from 'lucide-react';
import api from '../api';

const LiveAttendance = () => {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const wsRef = useRef(null);
  
  const [streamActive, setStreamActive] = useState(false);
  const [stats, setStats] = useState({ marked: 0, total: 0, elapsed: 0 });
  const [error, setError] = useState('');
  const [faces, setFaces] = useState([]);
  
  // Clean up function for video and websocket
  const stopMediaAndSocket = useCallback(() => {
    if (videoRef.current && videoRef.current.srcObject) {
      videoRef.current.srcObject.getTracks().forEach(track => track.stop());
    }
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.close();
    }
    setStreamActive(false);
  }, []);

  useEffect(() => {
    const initCamera = async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { width: 640, height: 480, facingMode: 'user' }
        });

        if (!videoRef.current) return;

        videoRef.current.srcObject = stream;
        await new Promise((resolve, reject) => {
          const onLoaded = () => {
            videoRef.current.removeEventListener('loadedmetadata', onLoaded);
            resolve(true);
          };
          const onError = () => {
            videoRef.current.removeEventListener('error', onError);
            reject(new Error('Video metadata load failed'));
          };
          videoRef.current.addEventListener('loadedmetadata', onLoaded);
          videoRef.current.addEventListener('error', onError);
        });

        videoRef.current.play().catch(() => {});
        setStreamActive(true);
      } catch (err) {
        console.error(err);
        setError('Camera access denied or unavailable. Please check permissions.');
      }
    };

    const initWebSocket = () => {
      const token = localStorage.getItem('access_token');
      // Construct WS URL from current window location but port 8000
      const wsUrl = `ws://localhost:8000/api/attendance/ws/${sessionId}?token=${token}`;
      
      wsRef.current = new WebSocket(wsUrl);
      
      wsRef.current.onopen = () => {
        console.log('WebSocket connected for face recognition stream.');
      };
      
      wsRef.current.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        if (data.type === 'frame_result') {
          setFaces(data.faces);
          setStats({
            marked: data.marked_count,
            total: data.total_enrolled,
            elapsed: data.elapsed_seconds
          });
          
          if (data.should_stop) {
            handleStopSession(false);
          }
        } else if (data.type === 'session_ended') {
          handleStopSession(false);
        } else if (data.type === 'error') {
          console.error('WS Error:', data.message);
        }
      };
      
      wsRef.current.onerror = (err) => {
        console.error('WebSocket Error', err);
        setError('WebSocket connection error.');
      };
      
      wsRef.current.onclose = () => {
        console.log('WebSocket disconnected.');
      };
    };

    initCamera().then(() => {
      if (!error) initWebSocket();
    });

    return stopMediaAndSocket;
  }, [sessionId, error, stopMediaAndSocket]);

  // Frame sending loop
  useEffect(() => {
    if (!streamActive || error) return;
    
    let animationFrameId;
    
    const sendFrame = () => {
      if (videoRef.current && canvasRef.current && wsRef.current?.readyState === WebSocket.OPEN) {
        const video = videoRef.current;
        const canvas = canvasRef.current;
        const context = canvas.getContext('2d');
        
        const videoWidth = video.videoWidth || 640;
        const videoHeight = video.videoHeight || 480;
        const scaleFactor = 0.5;

        if (canvas.width !== Math.floor(videoWidth * scaleFactor) || canvas.height !== Math.floor(videoHeight * scaleFactor)) {
          canvas.width = Math.floor(videoWidth * scaleFactor);
          canvas.height = Math.floor(videoHeight * scaleFactor);
        }

        if (canvas.width > 0 && context) {
          context.drawImage(video, 0, 0, canvas.width, canvas.height);
          canvas.toBlob(blob => {
            if (blob && wsRef.current?.readyState === WebSocket.OPEN) {
              wsRef.current.send(blob);
            }
          }, 'image/jpeg', 0.8);
        }
      }
      
      // Throttle frame rate by wrapping in setTimeout if needed, but rAF is ~60fps.
      // 5-10 fps is usually enough for face recognition
      setTimeout(() => {
        animationFrameId = requestAnimationFrame(sendFrame);
      }, 200); // Send frame every 200ms (~5 fps)
    };
    
    sendFrame();
    
    return () => {
      if (animationFrameId) cancelAnimationFrame(animationFrameId);
    };
  }, [streamActive, error]);

  const handleStopSession = async (manual = true) => {
    stopMediaAndSocket();
    if (manual) {
      try {
        await api.post(`/attendance/sessions/${sessionId}/stop`);
      } catch (err) {
        console.error('Error stopping session', err);
      }
    }
    navigate('/reports'); // Navigate to reports after stopping
  };

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)]">
      {/* Header Stats */}
      <div className="bg-white p-4 rounded-xl shadow-sm border border-slate-200 mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center space-x-6">
          <div className="flex items-center">
            <div className="w-3 h-3 bg-red-500 rounded-full animate-pulse mr-2"></div>
            <span className="font-bold text-slate-700">LIVE</span>
          </div>
          <div className="flex items-center text-slate-600 bg-slate-100 px-3 py-1 rounded-full">
            <ClockIcon className="w-4 h-4 mr-1.5" />
            <span className="font-mono text-sm">{Math.floor(stats.elapsed / 60)}:{(Math.floor(stats.elapsed % 60)).toString().padStart(2, '0')}</span>
          </div>
        </div>

        <div className="flex space-x-8">
          <div className="text-center">
            <div className="text-sm text-slate-500 font-medium flex items-center justify-center">
              <Users className="w-4 h-4 mr-1" /> Enrolled
            </div>
            <div className="text-xl font-bold text-slate-800">{stats.total}</div>
          </div>
          <div className="text-center">
            <div className="text-sm text-primary font-medium flex items-center justify-center">
              <UserCheck className="w-4 h-4 mr-1" /> Present
            </div>
            <div className="text-xl font-bold text-primary">{stats.marked}</div>
          </div>
        </div>

        <button 
          onClick={() => handleStopSession(true)}
          className="bg-red-500 hover:bg-red-600 text-white px-5 py-2 rounded-lg font-medium flex items-center transition-colors"
        >
          <StopCircle className="w-5 h-5 mr-2" />
          End Session
        </button>
      </div>

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-md mb-6">{error}</div>
      )}

      {/* Main Video Area */}
      <div className="flex-1 bg-black rounded-xl overflow-hidden relative shadow-lg border border-slate-800 flex items-center justify-center">
        {!streamActive && !error && (
          <div className="absolute inset-0 flex flex-col items-center justify-center text-white z-20">
            <Loader2 className="w-10 h-10 animate-spin mb-4 text-primary" />
            <p>Initializing Camera & AI Engine...</p>
          </div>
        )}
        
        {/* The video element */}
        <video 
          ref={videoRef} 
          autoPlay 
          playsInline 
          muted 
          className="w-full h-full object-contain"
        />
        
        {/* Hidden canvas for capturing frames */}
        <canvas ref={canvasRef} className="hidden" />
        
        {/* Bounding Boxes Overlay */}
        <div className="absolute inset-0 pointer-events-none">
          {videoRef.current && faces.map((face, i) => {
            // We must map the native video coordinates to the displayed CSS coordinates
            // This is a simplification assuming object-contain, it might need fine-tuning 
            // depending on video aspect ratio vs container aspect ratio.
            
            const video = videoRef.current;
            const canvas = canvasRef.current;
            const sourceWidth = canvas && canvas.width > 0 ? canvas.width : video.videoWidth;
            const sourceHeight = canvas && canvas.height > 0 ? canvas.height : video.videoHeight;

            const videoRatio = sourceWidth / sourceHeight;
            const containerRatio = video.clientWidth / video.clientHeight;
            
            let scaleX, scaleY, offsetX = 0, offsetY = 0;
            
            if (containerRatio > videoRatio) {
              // Pillarboxed (bars on sides)
              scaleY = video.clientHeight / sourceHeight;
              scaleX = scaleY;
              offsetX = (video.clientWidth - (sourceWidth * scaleX)) / 2;
            } else {
              // Letterboxed (bars on top/bottom)
              scaleX = video.clientWidth / sourceWidth;
              scaleY = scaleX;
              offsetY = (video.clientHeight - (sourceHeight * scaleY)) / 2;
            }
            
            const loc = face.location;
            const top = (loc.top * scaleY) + offsetY;
            const left = (loc.left * scaleX) + offsetX;
            const width = (loc.right - loc.left) * scaleX;
            const height = (loc.bottom - loc.top) * scaleY;
            
            const isRecognized = face.status === 'recognized';
            const colorClass = isRecognized ? 'border-green-500' : 'border-red-500';
            const bgClass = isRecognized ? 'bg-green-500' : 'bg-red-500';
            
            return (
              <div 
                key={i}
                className={`absolute border-2 ${colorClass} transition-all duration-200`}
                style={{ top, left, width, height }}
              >
                <div className={`absolute -bottom-7 left-1/2 -translate-x-1/2 ${bgClass} text-white text-xs font-bold px-2 py-1 rounded whitespace-nowrap`}>
                  {isRecognized ? `${face.student_name} (${face.confidence}%)` : 'Unknown'}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};

// Mini component for the clock icon to avoid an extra import
const ClockIcon = (props) => (
  <svg {...props} xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>
  </svg>
);

export default LiveAttendance;
