export interface Link {
    position: number;
    head: number;
    weight: number;
}

export interface Focus {
    side: "token" | "head";
    index: number;
}

interface Selection {
    masked: number;
    focus: Focus | undefined;
}

function strongest(links: Link[]): Link[] {
    const first = links.toSorted((left, right) => right.weight - left.weight)[0];
    return first ? [first] : [];
}

// Индексы узлов начинаются с нуля, а номер отключённой головы в протоколе — с единицы.
export function links(rows: number[][], { masked, focus }: Selection): Link[] {
    return rows.flatMap((weights, head) => {
        if (head + 1 === masked || (focus?.side === "head" && focus.index !== head)) {
            return [];
        }
        const edges = weights.map((weight, position) => ({ position, head, weight }));
        if (focus?.side === "token") {
            return edges.filter((edge) => edge.position === focus.index);
        }
        return focus ? edges : strongest(edges);
    });
}

const SPAN = 100;
const HALF = 0.5;
const BEND = 45;
const THICKNESS = 8;

export function curve(edge: Link, tokens: number, heads: number): string {
    const start = ((edge.position + HALF) * SPAN) / tokens;
    const end = ((edge.head + HALF) * SPAN) / heads;
    const controls = `${String(BEND)} ${String(start)} ${String(SPAN - BEND)} ${String(end)}`;
    return `M0 ${String(start)} C${controls} ${String(SPAN)} ${String(end)}`;
}

export function width(weight: number): number {
    return weight === 0 ? 0 : 1 + THICKNESS * weight;
}
