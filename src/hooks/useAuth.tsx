import { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { api } from '@/lib/api';

interface AuthContextType {
  token: string | null;
  userId: number | null;
  username: string | null;
  isLoggedIn: boolean;
  login: (userId: number, token: string, username: string) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType>({
  token: null,
  userId: null,
  username: null,
  isLoggedIn: false,
  login: () => {},
  logout: () => {},
});

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [userId, setUserId] = useState<number | null>(null);
  const [username, setUsername] = useState<string | null>(null);

  useEffect(() => {
    const savedToken = localStorage.getItem('vfit_token');
    const savedUserId = localStorage.getItem('vfit_user_id');
    const savedUsername = localStorage.getItem('vfit_username');
    if (savedToken) {
      setToken(savedToken);
      api.setToken(savedToken);
    }
    if (savedUserId) setUserId(Number(savedUserId));
    if (savedUsername) setUsername(savedUsername);
  }, []);

  const login = (uid: number, t: string, name: string) => {
    setToken(t);
    setUserId(uid);
    setUsername(name);
    api.setToken(t);
    localStorage.setItem('vfit_user_id', String(uid));
    localStorage.setItem('vfit_username', name);
  };

  const logout = () => {
    setToken(null);
    setUserId(null);
    setUsername(null);
    api.setToken(null);
    localStorage.removeItem('vfit_user_id');
    localStorage.removeItem('vfit_username');
  };

  return (
    <AuthContext.Provider value={{ token, userId, username, isLoggedIn: !!token, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
