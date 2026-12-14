import { type Arrow, origin, type Vector3 } from "../../../contracts/geometry";

export interface Point {
    x: number;
    y: number;
}
type Projection = (vector: Vector3) => Point;
const view = { width: 466, height: 258, x: 280, y: 165 };
const minimum = 1e-8;
export const horizontal = 180;
export const vertical = 90;

function rotation(yaw: number, pitch: number): Projection {
    const a = (yaw * Math.PI) / horizontal;
    const b = (pitch * Math.PI) / horizontal;
    return ([x, y, z]) => {
        const depth = z * Math.cos(a) + x * Math.sin(a);
        return { x: x * Math.cos(a) - z * Math.sin(a), y: depth * Math.sin(b) - y * Math.cos(b) };
    };
}
function bounds(values: number[]): { center: number; span: number } {
    const start = Math.min(...values);
    const end = Math.max(...values);
    return { center: (start + end) / 2, span: Math.max(minimum, end - start) };
}
export function projection(
    yaw: number,
    pitch: number,
    track: Vector3[],
    arrows: Arrow[],
): Projection {
    const rotate = rotation(yaw, pitch);
    const cloud = [origin, ...track, ...arrows.flatMap((arrow) => [arrow.from, arrow.to])].map(
        rotate,
    );
    const x = bounds(cloud.map((point) => point.x));
    const y = bounds(cloud.map((point) => point.y));
    const scale = Math.min(view.width / x.span, view.height / y.span);
    return (vector) => {
        const point = rotate(vector);
        return {
            x: view.x + (point.x - x.center) * scale,
            y: view.y + (point.y - y.center) * scale,
        };
    };
}
