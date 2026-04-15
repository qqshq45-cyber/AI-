import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { LoginPage } from '@/pages/LoginPage';
import { TryonPage } from '@/pages/TryonPage';
import { WardrobePage } from '@/pages/WardrobePage';

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isLoggedIn } = useAuth();
  if (!isLoggedIn) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/tryon" element={<ProtectedRoute><TryonPage /></ProtectedRoute>} />
      <Route path="/wardrobe" element={<ProtectedRoute><WardrobePage /></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/tryon" replace />} />
    </Routes>
  );
}
