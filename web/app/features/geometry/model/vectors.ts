import {
    add,
    type Arithmetic,
    type Arrow,
    origin,
    type Steering,
    type Vector3,
} from "../../../contracts/geometry";

export function at<T>(values: T[], index: number): T {
    const value = values[index];
    if (value === undefined) {
        throw new RangeError(`Нет данных для позиции ${String(index)}`);
    }
    return value;
}
export function sum(points: Arithmetic["points"], mode: "separate" | "sum"): Arrow[] {
    const a = at(points, 0);
    const b = at(points, 1);
    const c = at(points, 2);
    const d = add(a, b, -1);
    if (mode === "separate") {
        return [
            { label: "A", from: origin, to: a, style: "state" },
            { label: "B", from: origin, to: b, style: "attention" },
            { label: "C", from: origin, to: c, style: "mlp" },
        ];
    }
    return [
        { label: "A", from: origin, to: a, style: "state" },
        { label: "− B", from: a, to: d, style: "attention" },
        { label: "+ C", from: d, to: add(d, c), style: "mlp" },
        { label: "Результат", from: origin, to: add(d, c), style: "result" },
    ];
}
const scale = 100;
export function shift({ points, length, strength }: Steering): Arrow[] {
    // Закрепляем ось вдоль исходного состояния, чтобы сдвиг не вращал саму систему координат.
    const axis = at(points, 2);
    const parallel = at(points, 0).reduce((total, x, i) => total + x * at(axis, i), 0) / length;
    const normal = Math.sqrt(Math.max(0, length ** 2 - parallel ** 2));
    const direction: Vector3 = [parallel, normal, 0];
    const before: Vector3 = [length, 0, 0];
    const after = add(before, direction, strength / scale);
    return [
        { label: "Направление токена", from: origin, to: direction, style: "attention" },
        { label: "До", from: origin, to: before, style: "state" },
        { label: "После", from: origin, to: after, style: "result" },
        { label: "Добавка", from: before, to: after, style: "mlp" },
    ];
}
export function path(points: Vector3[], step: number): Arrow[] {
    const start = at(points, 0);
    const arrows: Arrow[] = [{ label: "Вход", from: origin, to: start, style: "state" }];
    if (step === 0) {
        return arrows;
    }
    const attention = at(points, 1);
    arrows.unshift({ label: "Состояние", from: origin, to: at(points, step), style: "result" });
    arrows.push({ label: "Поправка внимания", from: start, to: attention, style: "attention" });
    if (step === 2) {
        arrows.push({ label: "Поправка MLP", from: attention, to: at(points, 2), style: "mlp" });
    }
    return arrows;
}

export function stage(index: number): string {
    if (index === 0) {
        return "Вход в модель";
    }
    const label = index % 2 === 1 ? "после внимания" : "после MLP";
    return `Слой ${String(Math.ceil(index / 2))} · ${label}`;
}
