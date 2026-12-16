import { useEffect, useState } from "react";
import { getHealth } from "./services/api";

export default function App() {
  const [status, setStatus] = useState<string>("Checking backend...");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getHealth()
      .then((data) => {
        // Displays data.status (or stringifies the whole JSON if your key is named differently)
        setStatus(data.status ?? JSON.stringify(data));
      })
      .catch((err: Error) => {
        setError(err.message);
      });
  }, []);

  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col items-center justify-center p-8">
      <h1 className="text-3xl font-bold text-purple-500 mb-6">
        ProofLoop
      </h1>

      <div className="rounded-lg border border-slate-800 bg-slate-900 px-6 py-4 text-center">
        <p className="text-xs uppercase tracking-wider text-slate-400 mb-1">
          Backend Health Status
        </p>

        {error ? (
          <p className="text-red-400 font-medium">{error}</p>
        ) : (
          <p className="text-emerald-400 font-semibold text-lg">{status}</p>
        )}
      </div>
    </div>
  );
}