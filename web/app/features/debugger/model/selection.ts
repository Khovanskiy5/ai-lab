import { watch, type WatchSource } from "vue";

import type { WatchConfig } from "../../../contracts/lab";
import type { Send, State } from "./state";

export function selection(state: State): {
    jump: () => void;
    inspect: (offset: number, layer: number) => void;
} {
    const { follow, selected_pass: position, run, selected_layer: selected, active } = state;
    function jump(): void {
        follow.value = true;
        position.value = Math.max(0, (run.value?.passes.length ?? 1) - 1);
        selected.value = Math.max(1, active.value?.layers.length ?? 0);
    }

    function inspect(offset: number, layer: number): void {
        follow.value = false;
        position.value = offset;
        selected.value = layer;
    }

    return { jump, inspect };
}
export function changes(state: State, send: Send): void {
    transfer(state);
    watch([state.points, state.delay, state.watch_config], () => {
        if (state.busy.value) {
            send("configure", options(state));
        }
    });
}
function transfer(state: State): void {
    const {
        reference,
        patch_layer: patch,
        patch_offset: source,
        disabled_layer: disabled,
        limit,
    } = state;
    watch(reference, () => {
        patch.value = 0;
        source.value = 0;
    });
    watch(limit, () => {
        if (source.value >= limit.value) {
            source.value = 0;
        }
    });
    watch(disabled, () => {
        if (disabled.value) {
            patch.value = 0;
        }
    });
}
export function options(state: State): { points: number[]; delay: number; watch: WatchConfig } {
    const { points, delay, watch_config: settings } = state;
    return { points: points.value, delay: delay.value, watch: settings.value };
}
function sources(state: State): readonly WatchSource[] {
    const {
        inspecting,
        head,
        current,
        selected_layer: selected,
        frame,
        paused,
        busy,
        follow,
    } = state;
    return [
        inspecting,
        head,
        current,
        selected,
        () => frame.value?.end,
        () => frame.value?.middle,
        paused,
        busy,
        follow,
    ] as const;
}
export function snapshots(state: State, send: Send): void {
    const { inspecting, frame, follow, busy, paused } = state;
    watch(sources(state), (values, old) => {
        const id = ++state.sequence.value;
        if (values.some((item, i) => i !== 1 && item !== old[i])) {
            state.snapshot.value = undefined;
        }
        if (!inspecting.value || !frame.value || (follow.value && busy.value && !paused.value)) {
            return;
        }
        send("inspect", {
            offset: state.selected_pass.value,
            layer: state.selected_layer.value,
            head: state.head.value,
            request: id,
        });
    });
}
