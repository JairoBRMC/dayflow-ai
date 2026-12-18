interface Segment {
    label: string;
    value: number;
    colorClass: string;
}

interface SegmentedBarProps {
    title: string;
    segments: Segment[];
}

// "Segmented bar": un todo partido en proporciones, sin eje ni extremo cuadrado
// (rounded-full de punta a punta). Sin texto dentro de la barra -- cada parte es
// demasiado estrecha para un número legible con solo 3 categorías -- así que el
// nombre y el conteo van en la leyenda de debajo, con un swatch de color en vez
// de texto coloreado (la identidad va en la marca, nunca en el texto).
export function SegmentedBar({ title, segments }: SegmentedBarProps) {
    const total = segments.reduce((sum, segment) => sum + segment.value, 0);

    return (
        <div>
            <p className="mb-2 text-sm font-medium text-zinc-700 dark:text-zinc-300">{title}</p>
            <div className="flex h-2 gap-0.5 overflow-hidden rounded-full bg-white dark:bg-zinc-900">
                {total === 0 ? (
                    <div className="h-full w-full rounded-full bg-zinc-200 dark:bg-zinc-800" />
                ) : (
                    segments.map(
                        (segment) =>
                            segment.value > 0 && (
                                <div
                                    key={segment.label}
                                    className={`rounded-full ${segment.colorClass}`}
                                    style={{ flexGrow: segment.value, flexBasis: 0 }}
                                />
                            )
                    )
                )}
            </div>
            <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-zinc-600 dark:text-zinc-400">
                {segments.map((segment) => (
                    <li key={segment.label} className="flex items-center gap-1.5">
                        <span className={`h-2 w-2 shrink-0 rounded-full ${segment.colorClass}`} />
                        {segment.label}: {segment.value}
                    </li>
                ))}
            </ul>
        </div>
    );
}
