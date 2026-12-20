import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { onIdTokenChanged, type User } from "firebase/auth";
import {
  auth,
  enableLocalAuthPersistence,
  signInWithGoogle,
  signOutCurrentUser,
} from "../services/firebase";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  error: string | null;
  signIn: () => Promise<void>;
  signOut: (notice?: string) => Promise<void>;
  getIdToken: () => Promise<string>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function authErrorMessage(error: unknown): string {
  const code =
    typeof error === "object" &&
    error !== null &&
    "code" in error &&
    typeof error.code === "string"
      ? error.code
      : "";
  const messages: Record<string, string> = {
    "auth/unauthorized-domain": "This app domain is not authorized in Firebase Authentication.",
    "auth/operation-not-allowed": "Google sign-in is not enabled for this Firebase project.",
    "auth/popup-blocked": "Your browser blocked the Google sign-in window. Allow pop-ups and try again.",
    "auth/popup-closed-by-user": "The sign-in window was closed before sign-in finished.",
    "auth/cancelled-popup-request": "Another sign-in window is already open.",
    "auth/network-request-failed": "A network error interrupted sign-in. Check your connection and retry.",
  };
  return messages[code] ?? "Firebase authentication failed. Please try again.";
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const firebaseAuth = auth;
    if (!firebaseAuth) {
      setError("Firebase sign-in is not configured. Check the VITE_FIREBASE_* settings.");
      setLoading(false);
      return;
    }

    let active = true;
    let unsubscribe: (() => void) | undefined;

    void enableLocalAuthPersistence()
      .then(() => {
        if (!active) return;
        unsubscribe = onIdTokenChanged(
          firebaseAuth,
          (nextUser) => {
            if (!active) return;
            setUser(nextUser);
            if (nextUser) setError(null);
            setLoading(false);
          },
          (authError) => {
            if (!active) return;
            setUser(null);
            setError(authErrorMessage(authError));
            setLoading(false);
          },
        );
      })
      .catch((reason: unknown) => {
        if (!active) return;
        setError(reason instanceof Error ? reason.message : "Firebase could not be initialized.");
        setLoading(false);
      });

    return () => {
      active = false;
      unsubscribe?.();
    };
  }, []);

  const signIn = useCallback(async () => {
    setError(null);
    await signInWithGoogle();
  }, []);

  const signOut = useCallback(async (notice?: string) => {
    await signOutCurrentUser();
    setUser(null);
    setError(notice ?? null);
  }, []);

  const getIdToken = useCallback(async () => {
    const currentUser = auth?.currentUser;
    if (!currentUser) throw new Error("Please sign in to continue.");
    return currentUser.getIdToken();
  }, []);

  const value = useMemo(
    () => ({ user, loading, error, signIn, signOut, getIdToken }),
    [user, loading, error, signIn, signOut, getIdToken],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider.");
  return context;
}

export { authErrorMessage };
