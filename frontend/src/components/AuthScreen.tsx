import { useState } from "react";
import { authErrorMessage } from "../context/AuthContext";
import { firebaseConfigured, missingFirebaseKeys } from "../services/firebase";

interface AuthScreenProps {
  authError: string | null;
  signIn: () => Promise<void>;
}

export default function AuthScreen({ authError, signIn }: AuthScreenProps) {
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [busy, setBusy] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  async function handleSignIn() {
    setBusy(true);
    setLocalError(null);
    try {
      await signIn();
    } catch (reason) {
      const error = reason as { code?: string; message?: string };
      setLocalError(
        error.code
          ? authErrorMessage({ code: error.code })
          : error.message ?? "Google sign-in could not be completed.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="auth-title">
        <div className="brand-mark" aria-hidden="true">⚖</div>
        <p className="eyebrow">NYAYAAI LEGAL RESEARCH</p>
        <h1 id="auth-title">Thoughtful research.<br />Clearer answers.</h1>
        <p className="auth-description">
          Explore Indian law and case history with answers grounded in trusted sources.
        </p>

        {!firebaseConfigured ? (
          <div className="notice notice-error" role="alert">
            <strong>Firebase sign-in is not configured.</strong>
            <span>Add these public web settings to your frontend environment:</span>
            <code>{missingFirebaseKeys.map((key) => `VITE_FIREBASE_${key.replace(/[A-Z]/g, (letter) => `_${letter}`).toUpperCase()}`).join(", ")}</code>
          </div>
        ) : (
          <>
            <div className="auth-tabs" role="tablist" aria-label="Account access">
              <button
                className="auth-tab"
                type="button"
                role="tab"
                aria-selected={mode === "signin"}
                onClick={() => setMode("signin")}
              >
                Sign in
              </button>
              <button
                className="auth-tab"
                type="button"
                role="tab"
                aria-selected={mode === "signup"}
                onClick={() => setMode("signup")}
              >
                Create account
              </button>
            </div>
            <button className="google-button" type="button" onClick={handleSignIn} disabled={busy}>
              <GoogleMark />
              <span>{busy ? "Connecting to Google…" : mode === "signup" ? "Sign up with Google" : "Continue with Google"}</span>
            </button>
            <p className="auth-caption">New accounts are created securely through Google.</p>
          </>
        )}

        {(localError || authError) && (
          <div className="notice notice-error" role="alert">{localError ?? authError}</div>
        )}
        <p className="auth-legal">
          NyayaAI supports legal research and information. It is not a substitute for advice from a qualified legal professional.
        </p>
      </section>
    </main>
  );
}

function GoogleMark() {
  return (
    <svg className="google-mark" viewBox="0 0 48 48" aria-hidden="true">
      <path fill="#4285F4" d="M43.6 24.5c0-1.4-.1-2.8-.4-4.1H24v7.8h11a9.4 9.4 0 0 1-4.1 6.2v5.1h6.6c3.9-3.6 6.1-8.9 6.1-15Z" />
      <path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.5-4.9l-6.6-5.1c-1.8 1.2-4.1 2-6.9 2-5.3 0-9.8-3.6-11.4-8.4H5.8v5.3A20.4 20.4 0 0 0 24 44Z" />
      <path fill="#FBBC05" d="M12.6 27.6a12.3 12.3 0 0 1 0-7.2v-5.3H5.8a20.4 20.4 0 0 0 0 17.8l6.8-5.3Z" />
      <path fill="#EA4335" d="M24 12c3 0 5.7 1 7.8 3.1l5.8-5.8A19.4 19.4 0 0 0 24 4 20.4 20.4 0 0 0 5.8 15.1l6.8 5.3C14.2 15.6 18.7 12 24 12Z" />
    </svg>
  );
}
