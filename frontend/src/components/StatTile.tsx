interface StatTileProps {
    label: string;
    value: number;
    subLabel?: string;
}

// Figura de "stat tile": label en frase normal, valor grande (hero number de la
// tarjeta, no de toda la página -- aquí hay tres en fila), y una sub-línea
// opcional para un segundo dato relacionado (p. ej. "3 vencidas") que no compite
// por protagonismo con el número principal.
export function StatTile({ label, value, subLabel }: StatTileProps) {
    return (
        <div className="rounded-lg border border-zinc-200 p-4 dark:border-zinc-800">
            <p className="text-sm text-zinc-500 dark:text-zinc-400">{label}</p>
            <p className="mt-1 text-3xl font-semibold text-zinc-900 dark:text-zinc-50">{value}</p>
            {subLabel && <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">{subLabel}</p>}
        </div>
    );
}
