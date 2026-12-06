import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/Spinner";
import { useAuth } from "../context/useAuth";
import { inputClass, primaryButtonClass } from "../lib/ui";

export function LoginPage() {
    const { login, user } = useAuth();
    const navigate = useNavigate();
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState<string | null>(null);
    const [isSubmitting, setIsSubmitting] = useState(false);

    async function handleSubmit(event: FormEvent) {
        event.preventDefault();
        setError(null);
        setIsSubmitting(true);
        try {
            await login(email, password);
            navigate("/", { replace: true });
        } catch {
            setError("Email o contraseña incorrectos");
        } finally {
            setIsSubmitting(false);
        }
    }

    if (user) {
        return <Navigate to="/" replace />;
    }

    return (
        <div className="flex min-h-screen items-center justify-center p-6">
            <form onSubmit={handleSubmit} className="w-full max-w-sm space-y-4">
                <h1 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">Iniciar sesión</h1>
                {error && <ErrorBanner message={error} />}
                <label className="block space-y-1 text-sm">
                    <span className="text-zinc-700 dark:text-zinc-300">Email</span>
                    <input
                        type="email"
                        value={email}
                        onChange={(event) => setEmail(event.target.value)}
                        autoComplete="email"
                        required
                        className={`w-full ${inputClass}`}
                    />
                </label>
                <label className="block space-y-1 text-sm">
                    <span className="text-zinc-700 dark:text-zinc-300">Contraseña</span>
                    <input
                        type="password"
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        autoComplete="current-password"
                        required
                        className={`w-full ${inputClass}`}
                    />
                </label>
                <button type="submit" disabled={isSubmitting} className={`w-full ${primaryButtonClass}`}>
                    {isSubmitting && <Spinner />}
                    {isSubmitting ? "Entrando..." : "Entrar"}
                </button>
                <p className="text-sm text-zinc-500 dark:text-zinc-400">
                    ¿No tienes cuenta?{" "}
                    <Link to="/register" className="text-violet-600 hover:underline dark:text-violet-400">
                        Regístrate
                    </Link>
                </p>
            </form>
        </div>
    );
}
