import { getApps, initializeApp } from "firebase/app";
import {
  browserLocalPersistence,
  getAuth,
  GoogleAuthProvider,
  setPersistence,
  signInWithPopup,
  signOut,
  type Auth,
  type User,
} from "firebase/auth";

const config = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
};

const requiredKeys = ["apiKey", "authDomain", "projectId", "appId"] as const;
export const missingFirebaseKeys = requiredKeys.filter((key) => !config[key]);
export const firebaseConfigured = missingFirebaseKeys.length === 0;

const firebaseApp = firebaseConfigured
  ? getApps()[0] ?? initializeApp(config)
  : null;

export const auth: Auth | null = firebaseApp ? getAuth(firebaseApp) : null;
export const googleProvider = new GoogleAuthProvider();
googleProvider.setCustomParameters({ prompt: "select_account" });

export async function enableLocalAuthPersistence(): Promise<void> {
  if (auth) await setPersistence(auth, browserLocalPersistence);
}

export async function signInWithGoogle(): Promise<User> {
  if (!auth) throw new Error("Firebase sign-in is not configured.");
  const result = await signInWithPopup(auth, googleProvider);
  return result.user;
}

export async function signOutCurrentUser(): Promise<void> {
  if (auth) await signOut(auth);
}
