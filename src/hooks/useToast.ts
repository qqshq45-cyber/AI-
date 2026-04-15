import { useState } from 'react';

interface Toast {
  id: number;
  message: string;
  type: 'success' | 'error' | 'info';
}

let nextId = 0;
const listeners: Set<(toasts: Toast[]) => void> = new Set();
let currentToasts: Toast[] = [];

function notify() {
  listeners.forEach(l => l([...currentToasts]));
}

export function toast(type: Toast['type'], message: string) {
  const id = nextId++;
  currentToasts = [...currentToasts, { id, message, type }];
  notify();
  setTimeout(() => {
    currentToasts = currentToasts.filter(t => t.id !== id);
    notify();
  }, 3000);
}

export function useToasts() {
  const [toasts, setToasts] = useState<Toast[]>(currentToasts);
  listeners.add(setToasts);
  return toasts;
}
