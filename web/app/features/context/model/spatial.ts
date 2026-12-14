import type { Space, Vector } from "./context";

export interface Camera {
    yaw: number;
    pitch: number;
    zoom: number;
}
interface Screen {
    x: number;
    y: number;
}
interface Trail {
    side: string;
    points: Screen[];
    past: string;
    future: string;
    current: Screen | undefined;
}
const origin: Vector = [0, 0, 0];
export const limit = 180;
export const tilt = 90;
const center = { x: 300, y: 210 };
const radius = 175;
const minimum = 1e-10;
const basis: Vector[] = [
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
];
const axis = 28;

export function camera(): Camera {
    return { yaw: -30, pitch: 20, zoom: 1 };
}
function rotate([x, y, z]: Vector, view: Camera): Screen {
    const yaw = (view.yaw * Math.PI) / limit;
    const pitch = (view.pitch * Math.PI) / limit;
    const depth = z * Math.cos(yaw) - x * Math.sin(yaw);
    return {
        x: x * Math.cos(yaw) + z * Math.sin(yaw),
        y: depth * Math.sin(pitch) - y * Math.cos(pitch),
    };
}
export function axes(view: Camera): Screen[] {
    return basis.map((vector) => {
        const point = rotate(vector, view);
        return { x: point.x * axis, y: point.y * axis };
    });
}
function path(points: Screen[]): string {
    return points.map(({ x, y }) => `${String(x)},${String(y)}`).join(" ");
}
function midpoint(space: Space, index: number, view: Camera): Screen {
    const left = rotate(space[0][index] ?? origin, view);
    const right = rotate(space[1][index] ?? origin, view);
    return { x: (left.x + right.x) / 2, y: (left.y + right.y) / 2 };
}
export function trails(space: Space, index: number, view: Camera): Trail[] {
    const extent = Math.max(minimum, ...space.flat().map((point) => Math.hypot(...point)));
    const scale = radius / extent;
    const focus = midpoint(space, index, view);
    const shift = Math.max(0, view.zoom - 1);
    function project(point: Vector): Screen {
        const { x, y } = rotate(point, view);
        return {
            x: center.x + scale * (x * view.zoom - shift * focus.x),
            y: center.y + scale * (y * view.zoom - shift * focus.y),
        };
    }
    return space.map((series, i) => {
        const points = series.map(project);
        return {
            side: i === 0 ? "a" : "b",
            points,
            past: path(points.slice(0, index + 1)),
            future: path(points.slice(index)),
            current: points[index],
        };
    });
}
