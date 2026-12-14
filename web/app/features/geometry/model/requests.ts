import type { GeometryRequest, GeometryResult, Parts, Steering } from "../../../contracts/geometry";
import { examples } from "../../debugger/model/examples";

export type Tab = GeometryResult["operation"];
export interface Destination {
    layer: number;
    target: string;
    prompt: string;
}
export interface Draft {
    prompt: string;
    words: string;
    spaces: boolean;
    terms: string[];
    layer: number;
    strength: number;
    target: string;
}
export const phrases = [
    [examples[0].prompt, "+, -, *, /"],
    [examples[1].prompt, "-, +, *, /"],
    [examples[2].prompt, "*, +, -, /"],
] as const;
export const triples = [
    ["add", "+", "-"],
    ["push", "pop", "shift"],
    ["get", "read", "write"],
] as const;

export function defaults(): Draft {
    return {
        prompt: phrases[0][0],
        words: phrases[0][1],
        spaces: true,
        terms: [...triples[0]],
        layer: 23,
        strength: 1,
        target: "+",
    };
}
export function direction(draft: Draft, { prompt, target, layer }: Destination): Draft {
    return { ...draft, prompt, layer, spaces: target.startsWith(" "), target: target.trim() };
}

function candidates(words: string): string[] {
    return words
        .split(",")
        .map((word) => word.trim())
        .filter(Boolean);
}
export function preset(draft: Draft, tab: Tab, index: number): Draft {
    if (tab === "math") {
        return { ...draft, spaces: true, terms: [...(triples[index] ?? triples[0])] };
    }
    const [prompt, words] = phrases[index] ?? phrases[0];
    const [target = ""] = candidates(words);
    return { ...draft, prompt, words, target, spaces: true };
}
function tokens(tab: Tab, draft: Draft): string[] {
    switch (tab) {
        case "math":
            return draft.terms;
        case "path":
            return candidates(draft.words);
        case "steer":
            return [draft.target];
    }
}
export function request(operation: Tab, draft: Draft): GeometryRequest {
    const { prompt, layer, strength } = draft;
    const prefix = draft.spaces ? " " : "";
    const words = tokens(operation, draft).map((word) => `${prefix}${word.trim()}`);
    return { kind: "geometry", operation, prompt, layer, strength, words };
}
function changed(parts: Parts[], words: string[]): boolean {
    return parts.length !== words.length || parts.some((part, index) => part.text !== words[index]);
}
function shifted(result: Steering, wanted: GeometryRequest): boolean {
    return (
        result.prompt !== wanted.prompt ||
        result.layer !== wanted.layer ||
        result.strength !== wanted.strength ||
        result.target.text !== wanted.words[0]
    );
}
export function stale(result: GeometryResult | undefined, wanted: GeometryRequest): boolean {
    switch (result?.operation) {
        case undefined:
            return false;
        case "math":
            return changed(result.parts, wanted.words);
        case "path":
            return result.prompt !== wanted.prompt || changed(result.candidates, wanted.words);
        case "steer":
            return shifted(result, wanted);
    }
}
