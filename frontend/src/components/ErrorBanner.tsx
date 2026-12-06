interface ErrorBannerProps {
    message: string;
    className?: string;
}

// Un único lugar para el estilo de "algo falló" -- antes cada formulario tenía
// su propia clase *-error casi idéntica repetida en su .css.
export function ErrorBanner({ message, className = "" }: ErrorBannerProps) {
    return (
        <p
            role="alert"
            className={`rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-300 ${className}`}
        >
            {message}
        </p>
    );
}
