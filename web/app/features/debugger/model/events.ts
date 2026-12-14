import { complete, type Pass, type Signal } from "../../../contracts/trace";
import type { State } from "./state";

type EventOf<K extends Signal["type"]> = Extract<Signal, { type: K }>;
function receive(state: State, event: EventOf<"lab">): void {
    const {
        lab_pending: waiting,
        geometry_signal: geometry,
        study_results: results,
        lab_signal: response,
    } = state;
    waiting.value = false;
    if (event.kind === "geometry") {
        geometry.value = event.data;
    } else if (event.kind === "study") {
        results.value = {
            ...results.value,
            [event.data.name]: event.data.output,
        };
    } else {
        response.value = event;
    }
}
function connect(state: State, event: EventOf<"ready">): void {
    state.inventory.value = event.inventory;
    state.live_overfit.value = Boolean(event.live_overfit);
    state.live_geometry.value = Boolean(event.live_geometry);
    state.live_studies.value = Boolean(event.live_studies);
    state.width.value = event.width;
    state.neurons.value = event.neurons;
    state.vocab.value = event.vocab;
    state.model.value = event.model;
    state.layer_count.value = event.layers;
    state.head_count.value = event.heads;
    state.connected.value = true;
    state.status.value = "Готово к запуску";
}
function record(pass: Pass, event: EventOf<"middle" | "end" | "output">): void {
    if (event.type === "middle") {
        pass.layers.push({
            before: pass.layers.at(-1)?.end ?? pass.input,
            middle: event.reading,
            attention: event.attention,
            attention_delta: event.delta,
        });
    } else if (event.type === "end") {
        close(pass, event);
    } else {
        complete(pass, event);
    }
}
export function append(state: State, event: EventOf<"input" | "middle" | "end" | "output">): void {
    const { run, active, status } = state;
    if (!run.value) {
        return;
    }
    if (event.type === "input") {
        run.value.passes.push({
            tokens: event.tokens,
            token_ids: event.token_ids,
            input: event.reading,
            layers: [],
        });
        status.value = "Выполняется";
    } else if (active.value) {
        if (event.type === "output") {
            run.value.text = event.text;
        }
        record(active.value, event);
    }
}
function progress(state: State, event: EventOf<"paused" | "running">): void {
    const { paused, status } = state;
    if (event.type === "running") {
        paused.value = false;
        status.value = "Выполняется";
        return;
    }
    paused.value = true;
    const reason = event.hit === true ? "порог достигнут · " : "";
    const phase = event.phase === "middle" ? "после внимания" : "выход";
    status.value = `Пауза · ${reason}слой ${String(event.layer)} · ${phase}`;
}
function finish(
    state: State,
    event: EventOf<"done" | "error">,
    complete: (message: string) => void,
): void {
    if (event.type === "error") {
        if (state.lab_pending.value) {
            state.lab_error.value = event.message;
            state.lab_pending.value = false;
            return;
        }
        complete(event.message);
        return;
    }
    const reasons: Record<string, string> = { stop: "Остановлено", eos: "Конец текста" };
    complete(reasons[event.reason] ?? "Расчёт завершён");
}
function update(
    state: State,
    event: EventOf<"input" | "middle" | "end" | "output">,
    jump: () => void,
): void {
    append(state, event);
    if (state.follow.value) {
        jump();
    }
}
function snapshot(state: State, event: EventOf<"snapshot">): void {
    if (event.request === state.sequence.value) {
        state.snapshot.value = event.data;
    }
}
export function events(state: State, complete: (message: string) => void, jump: () => void) {
    return (event: Signal): void => {
        switch (event.type) {
            case "lab":
                receive(state, event);
                break;
            case "ready":
                connect(state, event);
                break;
            case "snapshot":
                snapshot(state, event);
                break;
            case "error":
            case "done":
                finish(state, event, complete);
                break;
            case "running":
            case "paused":
                progress(state, event);
                break;
            default:
                update(state, event, jump);
        }
    };
}

function close(pass: Pass, event: EventOf<"end">): void {
    if (event.bypass) {
        pass.layers.push({ before: pass.layers.at(-1)?.end ?? pass.input });
    }
    const frame = pass.layers[event.layer - 1];
    if (!frame) {
        throw new Error("Получен конец неизвестного слоя.");
    }
    Object.assign(frame, {
        end: event.reading,
        neurons: event.neurons,
        mlp_delta: event.delta,
        bypass: event.bypass,
        sample: event.sample,
        edit: event.edit,
        patched: event.patched,
    });
}
