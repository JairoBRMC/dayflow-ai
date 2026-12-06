interface SpinnerProps {
    /** Si se pasa, se muestra junto al icono (p. ej. "Cargando tareas..."). Sin
     * ella, el spinner es solo el icono -- pensado para ir dentro de un botón. */
    label?: string;
    className?: string;
}

export function Spinner({ label, className = "" }: SpinnerProps) {
    return (
        <span className={`inline-flex items-center gap-2 ${className}`} role="status" aria-live="polite">
            <span
                className="h-4 w-4 shrink-0 animate-spin rounded-full border-2 border-current border-t-transparent"
                aria-hidden="true"
            />
            {label && <span className="text-sm">{label}</span>}
        </span>
    );
}
