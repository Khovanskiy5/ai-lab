interface Group {
    index: number;
    count: number;
    anchor: number | null;
    peak: number | null;
    members: { index: number; cosine: number }[];
}

export interface Atlas {
    neuron: number | null;
    groups: Group[];
    unassigned: number;
}

interface Context {
    prefix: string;
    token: string;
}

export function peakContext(tokens: string[][], peak: number | null): Context | undefined {
    if (peak === null) {
        return undefined;
    }
    let position = peak;
    for (const row of tokens) {
        const token = row[position];
        if (token !== undefined) {
            return { prefix: row.slice(0, position).join(""), token };
        }
        position -= row.length;
    }
    return undefined;
}
