import type { Snapshot } from "../../../contracts/trace";

type Captured = NonNullable<Snapshot["equations"]>;
export type Projection = keyof Captured["linear"];
type Packed = NonNullable<Captured["linear"][Projection]>;
interface Columns {
    width: number;
    x: number[];
    w: number[];
    tail: number[];
    bias: number[] | undefined;
}

const bytes = Float32Array.BYTES_PER_ELEMENT;
function unpack(encoded: string): number[] {
    const binary = atob(encoded);
    const view = new DataView(Uint8Array.from(binary, (char) => char.charCodeAt(0)).buffer);
    return Array.from({ length: view.byteLength / bytes }, (_, i) =>
        view.getFloat32(i * bytes, true),
    );
}

const projections = new WeakMap<Packed, Columns>();
export function columns(packed: Packed): Columns {
    const saved = projections.get(packed);
    if (saved) {
        return saved;
    }
    const result = {
        width: packed.width,
        x: unpack(packed.x),
        w: unpack(packed.w),
        tail: unpack(packed.tail),
        bias: packed.bias === undefined ? undefined : unpack(packed.bias),
    };
    projections.set(packed, result);
    return result;
}

const cache = new WeakMap<Captured, Partial<Record<keyof Captured, number[]>>>();
export function operand(
    snapshot: Snapshot,
    key: Exclude<keyof Captured, "linear">,
): number[] | undefined {
    const captured = snapshot.equations;
    const field = captured?.[key];
    if (!captured || field === undefined) {
        return undefined;
    }
    const arrays = cache.get(captured) ?? {};
    cache.set(captured, arrays);
    arrays[key] ??= unpack(typeof field === "string" ? field : field.gain);
    return arrays[key];
}

export function rawKey(snapshot: Snapshot, position: number): number[] | undefined {
    const width = snapshot.q?.length;
    if (width === undefined || !width) {
        return undefined;
    }
    const row = operand(snapshot, "raw_k")?.slice(position * width, (position + 1) * width);
    return row?.length === width ? row : undefined;
}
