import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import api from '../api';
import { Loader2, Eye, EyeOff, CheckCircle, GraduationCap } from 'lucide-react';

const Register = () => {
  const [form, setForm] = useState({ name: '', email: '', password: '', confirmPassword: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const navigate = useNavigate();

  const handleChange = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  const getStrength = (p) => {
    if (!p) return null;
    if (p.length < 6) return { label: 'Weak', color: '#dc2626', pct: '25%' };
    if (p.length < 8) return { label: 'Fair', color: '#d97706', pct: '50%' };
    if (p.length < 12) return { label: 'Good', color: '#4f46e5', pct: '75%' };
    return { label: 'Strong', color: '#059669', pct: '100%' };
  };

  const strength = getStrength(form.password);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (form.password !== form.confirmPassword) { setError('Passwords do not match.'); return; }
    if (form.password.length < 8) { setError('Password must be at least 8 characters.'); return; }
    setLoading(true);
    try {
      await api.post('/auth/teacher/register', {
        name: form.name,
        email: form.email,
        password: form.password,
      });
      setSuccess(true);
      setTimeout(() => navigate('/login'), 2500);
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <div className="min-h-screen dot-pattern flex items-center justify-center p-4 bg-background">
        <div className="card p-10 text-center max-w-sm w-full animate-slide-up">
          <div className="w-14 h-14 rounded-full flex items-center justify-center bg-tertiary-container mx-auto mb-4">
            <CheckCircle className="w-7 h-7 text-tertiary" />
          </div>
          <h2 className="font-headline text-xl font-bold text-on-surface mb-1">Account Created!</h2>
          <p className="text-sm text-on-surface-variant">Redirecting you to sign in…</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen dot-pattern flex items-center justify-center p-4 bg-background">
      <div className="w-full max-w-sm animate-slide-up">

        {/* Brand */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-primary-container mb-4">
            <GraduationCap className="w-7 h-7 text-primary" />
          </div>
          <h1 className="font-headline text-2xl font-bold text-on-surface">Create Account</h1>
          <p className="text-sm text-on-surface-variant mt-1">Register as a faculty instructor</p>
        </div>

        {/* Card */}
        <div className="card p-6">
          {error && (
            <div className="mb-4 px-3 py-2.5 rounded-lg text-sm font-medium animate-fade-in"
              style={{ background: '#fee2e2', color: '#991b1b', border: '1px solid #fca5a5' }}>
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Full Name</label>
              <input type="text" required className="input-field" placeholder="Dr. Jane Smith"
                value={form.name} onChange={handleChange('name')} />
            </div>

            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Institutional Email</label>
              <input type="email" required className="input-field" placeholder="faculty@college.edu"
                value={form.email} onChange={handleChange('email')} />
            </div>

            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Password</label>
              <div className="relative">
                <input type={showPassword ? 'text' : 'password'} required className="input-field pr-10"
                  placeholder="Min. 8 characters" value={form.password} onChange={handleChange('password')} />
                <button type="button" onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-on-surface-variant hover:text-on-surface transition-colors">
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              {strength && (
                <div className="mt-1.5">
                  <div className="h-1 rounded-full bg-surface-container-high overflow-hidden">
                    <div className="h-full rounded-full transition-all duration-500"
                      style={{ width: strength.pct, background: strength.color }} />
                  </div>
                  <p className="text-[11px] mt-1 font-medium" style={{ color: strength.color }}>{strength.label}</p>
                </div>
              )}
            </div>

            <div>
              <label className="block text-xs font-semibold text-on-surface-variant uppercase tracking-wider mb-1.5">Confirm Password</label>
              <div className="relative">
                <input type={showConfirm ? 'text' : 'password'} required className="input-field pr-10"
                  placeholder="Re-enter your password" value={form.confirmPassword} onChange={handleChange('confirmPassword')} />
                <button type="button" onClick={() => setShowConfirm(!showConfirm)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-on-surface-variant hover:text-on-surface transition-colors">
                  {showConfirm ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              {form.confirmPassword && form.password !== form.confirmPassword && (
                <p className="text-[11px] mt-1 text-error">Passwords don't match</p>
              )}
            </div>

            <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Create Account'}
            </button>
          </form>

          <p className="text-center text-sm text-on-surface-variant mt-5">
            Already have an account?{' '}
            <Link to="/login" className="text-primary font-semibold hover:underline">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  );
};

export default Register;
