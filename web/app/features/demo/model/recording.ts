import type { Run, Signal } from "../../../contracts/trace";
import { append } from "../../debugger/model/events";
import { state } from "../../debugger/model/state";

const limit = 3;
const heads = 14;
const layers = 24;
const readings = layers * 2 + 1;
const size = readings + 1;
const invalid = "Запись повреждена или не соответствует примеру.";
type Step = Extract<Signal, { type: "input" | "middle" | "end" | "output" }>;

function sequence(index: number): Step["type"] {
    if (!index) {
        return "input";
    }
    if (index === readings) {
        return "output";
    }
    return index % 2 ? "middle" : "end";
}
function step(item: unknown, index: number): item is Step {
    if (item === null || typeof item !== "object" || !("type" in item)) {
        return false;
    }
    if (item.type !== sequence(index)) {
        return false;
    }
    if (index === 0 || index === readings) {
        return true;
    }
    return "layer" in item && item.layer === Math.ceil(index / 2);
}
function matches(event: Step, prompt: string): boolean {
    switch (event.type) {
        case "input":
            return event.tokens.join("").replaceAll("␣", " ").startsWith(prompt);
        case "middle":
            return event.attention.length === heads;
        case "end":
            return !event.bypass;
        case "output":
            return event.scores.length === readings && event.ranks.length === readings;
    }
}
export function decode(payload: unknown, prompt: string): Run {
    if (!Array.isArray(payload) || payload.length !== limit * size) {
        throw new Error(invalid);
    }
    const data = state();
    data.run.value = {
        prompt,
        limit,
        disabled_layer: 0,
        disabled_head: 0,
        patch_layer: 0,
        patch_offset: 0,
        text: "",
        passes: [],
    };
    payload.forEach((item: unknown, index) => {
        if (!step(item, index % size) || !matches(item, prompt)) {
            throw new Error(invalid);
        }
        append(data, item);
    });
    return data.run.value;
}
