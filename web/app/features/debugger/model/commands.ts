import { onBeforeUnmount, type Ref, watch } from "vue";

import type { GeometryRequest } from "../../../contracts/geometry";
import type { LabRequest } from "../../../contracts/lab";
import type { Run } from "../../../contracts/trace";
import type { StudyRequest } from "../../../contracts/workspace";
import { replay } from "./replay";
import { options } from "./selection";
import type { Send, State } from "./state";

type Request = LabRequest | GeometryRequest | StudyRequest;
interface Actions {
    request: (request: Request) => void;
    pin: () => void;
    edit: (neuron: number, value: number) => void;
}
interface Playback {
    start: (step?: boolean) => void;
    control: (action: string) => void;
    finish: (message: string) => void;
}
function owner(request: Request): string {
    if (request.kind === "study") {
        return request.name;
    }
    return request.kind === "geometry" ? "geometry" : "lab";
}
function submit(state: State, send: Send, request: Request): void {
    const {
        busy,
        lab_pending: waiting,
        connected,
        inventory,
        lab_error: failure,
        lab_owner: destination,
    } = state;
    if (busy.value || waiting.value || !connected.value || !inventory.value) {
        return;
    }
    failure.value = "";
    destination.value = owner(request);
    waiting.value = true;
    send("lab", request);
}
export function actions(state: State, send: Send): Actions {
    const { busy, reference, run, patch_layer: patch, paused, follow, frame } = state;
    const request = (request: Request): void => {
        submit(state, send, request);
    };
    function pin(): void {
        if (!busy.value && run.value) {
            send("pin");
            reference.value = run.value;
            patch.value = 0;
        }
    }
    function edit(neuron: number, value: number): void {
        if (!paused.value || !follow.value || frame.value?.end || !frame.value?.middle) {
            return;
        }
        send("edit", { neuron, value });
        paused.value = false;
    }
    return { request, pin, edit };
}
function config(state: State): Omit<Run, "text" | "passes"> {
    const {
        prompt,
        limit,
        disabled_layer: disabled,
        disabled_head: mask,
        patch_layer: patch,
        patch_offset: source,
    } = state;
    return {
        prompt: prompt.value,
        limit: limit.value,
        disabled_layer: disabled.value,
        disabled_head: disabled.value ? mask.value : 0,
        patch_layer: disabled.value ? 0 : patch.value,
        patch_offset: source.value,
    };
}
const DEBOUNCE = 450;
function sources(state: State): (Ref<boolean> | Ref<string> | Ref<number>)[] {
    return [
        state.auto,
        state.prompt,
        state.limit,
        state.disabled_layer,
        state.disabled_head,
        state.patch_layer,
        state.patch_offset,
    ];
}
function scheduler(state: State, trigger: () => void, reset: () => void): () => void {
    let debounce: ReturnType<typeof setTimeout>;
    function cancel(): void {
        clearTimeout(debounce);
        reset();
    }
    watch(sources(state), () => {
        cancel();
        if (state.auto.value && state.connected.value && state.prompt.value.trim()) {
            debounce = setTimeout(trigger, DEBOUNCE);
        }
    });
    onBeforeUnmount(cancel);
    watch(state.connected, cancel);
    return cancel;
}
interface Automatic {
    cancel: () => void;
    restart: () => void;
}
function automatic(state: State, send: Send, start: () => void): Automatic {
    const { auto, busy, connected } = state;
    const queue = { pending: false };
    function restart(): void {
        if (queue.pending && auto.value && connected.value) {
            start();
        }
        queue.pending = false;
    }
    function trigger(): void {
        if (!busy.value) {
            start();
            return;
        }
        queue.pending = true;
        state.stopping.value = true;
        send("stop");
    }
    const cancel = scheduler(state, trigger, () => {
        queue.pending = false;
    });
    return { cancel, restart };
}
function launch(state: State, send: Send, jump: () => void, cancel: () => void): Playback["start"] {
    const { connected, busy, lab_pending: waiting, prompt, run, status, reference } = state;
    return function start(...mode: [step?: boolean]): void {
        if (!connected.value || busy.value || waiting.value || !prompt.value.trim()) {
            return;
        }
        cancel();
        const settings = config(state);
        run.value = { ...settings, text: "", passes: [] };
        jump();
        busy.value = true;
        status.value = "Получаем входные данные…";
        const watched =
            reference.value?.passes.flatMap((pass) =>
                pass.target_id === undefined ? [] : [pass.target_id],
            ) ?? [];
        send("start", { ...settings, ...options(state), step: mode[0] ?? false, watched });
    };
}
function playback(
    state: State,
    send: Send,
    jump: () => void,
    cancel: () => void,
): Playback["control"] {
    const { busy, paused, stopping } = state;
    return function control(action: string): void {
        if (!busy.value || stopping.value) {
            return;
        }
        if (action === "stop") {
            cancel();
            stopping.value = true;
        } else if (action !== "pause") {
            jump();
            paused.value = false;
        }
        send(action);
    };
}
export function commands(
    state: State,
    send: Send,
    jump: () => void,
): Playback & ReturnType<typeof replay> {
    const { busy, paused, stopping, status } = state;
    const auto = automatic(state, send, () => {
        start();
    });
    const start = launch(state, send, jump, auto.cancel);
    const control = playback(state, send, jump, auto.cancel);
    function finish(message: string): void {
        busy.value = false;
        paused.value = false;
        stopping.value = false;
        status.value = message;
        auto.restart();
    }
    return { start, control, finish, ...replay(state, send, start, jump) };
}
