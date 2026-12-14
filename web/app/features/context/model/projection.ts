import type { Point, Step } from "./context";

interface Coordinates {
    x: number;
    y: number;
}
type Line = Record<"a" | "b", Coordinates>;
interface Projection {
    lines: Line[];
    origin: Coordinates;
    peak: number;
    angles: string;
    points: Coordinates[];
    route: (side: keyof Line) => string;
}
export const sides = ["a", "b"] as const;
const plane = { width: 368, height: 244, x: 220, y: 154 };
const axis = { left: 18, width: 404, bottom: 112, height: 90 };
const minimum = 1e-10;

function projector(steps: Step[]): (point: Point) => Coordinates {
    const points = steps.flatMap((s) => [s.a, s.b]);
    const xs = points.map(([x]) => x);
    const ys = points.map(([, y]) => y);
    const center = {
        x: (Math.min(...xs) + Math.max(...xs)) / 2,
        y: (Math.min(...ys) + Math.max(...ys)) / 2,
    };
    const scale =
        1 /
        Math.max(
            (Math.max(...xs) - Math.min(...xs)) / plane.width,
            (Math.max(...ys) - Math.min(...ys)) / plane.height,
            minimum,
        );
    return ([x, y]) => ({
        x: plane.x + (x - center.x) * scale,
        y: plane.y - (y - center.y) * scale,
    });
}
function polyline(points: Coordinates[]): string {
    return points.map((p) => `${String(p.x)},${String(p.y)}`).join(" ");
}
export function project(steps: Step[]): Projection {
    const place = projector(steps);
    const lines = steps.map((s) => ({ a: place(s.a), b: place(s.b) }));
    const peak = Math.max(...steps.map((s) => s.angle), 1);
    const points = steps.map((s) => ({
        x: axis.left + (s.layer * axis.width) / Math.max(1, steps.length - 1),
        y: axis.bottom - (s.angle * axis.height) / peak,
    }));
    return {
        lines,
        origin: place([0, 0]),
        peak,
        points,
        angles: polyline(points),
        route: (side) => polyline(lines.map((p) => p[side])),
    };
}
export function locate(event: PointerEvent): Coordinates | undefined {
    const target = event.currentTarget;
    if (!(target instanceof SVGSVGElement)) {
        return undefined;
    }
    const matrix = target.getScreenCTM();
    return matrix === null
        ? undefined
        : new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
}
export function layer(x: number, last: number): number {
    return Math.max(0, Math.min(last, Math.round(((x - axis.left) * last) / axis.width)));
}
export function nearest(point: Coordinates, lines: Line[]): number {
    let distance = Infinity;
    let index = 0;
    lines.forEach((line, i) => {
        for (const side of sides) {
            const gap = Math.hypot(line[side].x - point.x, line[side].y - point.y);
            if (gap < distance) {
                distance = gap;
                index = i;
            }
        }
    });
    return index;
}
