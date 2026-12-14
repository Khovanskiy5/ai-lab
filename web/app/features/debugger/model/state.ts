import { computed, type ComputedRef, type Ref, ref, shallowRef } from "vue";

import type { GeometryResult } from "../../../contracts/geometry";
import type { Inventory, LabSignal, WatchConfig } from "../../../contracts/lab";
import { type Frame, type Pass, type Run, type Snapshot } from "../../../contracts/trace";
import type { Study } from "../../../contracts/workspace";
import { examples } from "./examples";

const DEFAULTS = { limit: 3, delay: 80, layers: 24, heads: 14, width: 896, neurons: 4864 };
interface Studies {
    inventory: Ref<Inventory | undefined>;
    live_overfit: Ref<boolean>;
    live_geometry: Ref<boolean>;
    watch_config: Ref<WatchConfig>;
    lab_pending: Ref<boolean>;
    lab_error: Ref<string>;
    lab_signal: Ref<LabSignal | undefined>;
    geometry_signal: Ref<GeometryResult | undefined>;
    live_studies: Ref<boolean>;
    study_results: Ref<Partial<Record<Study, unknown>>>;
    lab_owner: Ref<string>;
}
interface Parameters {
    prompt: Ref<string>;
    limit: Ref<number>;
    delay: Ref<number>;
    points: Ref<number[]>;
    disabled_layer: Ref<number>;
    disabled_head: Ref<number>;
    auto: Ref<boolean>;
    follow: Ref<boolean>;
}
interface Connection {
    status: Ref<string>;
    connected: Ref<boolean>;
    busy: Ref<boolean>;
    paused: Ref<boolean>;
    stopping: Ref<boolean>;
    model: Ref<string>;
    layer_count: Ref<number>;
    head_count: Ref<number>;
    width: Ref<number>;
    neurons: Ref<number>;
    vocab: Ref<number>;
}
interface History {
    head: Ref<number>;
    snapshot: Ref<Snapshot | null | undefined>;
    inspecting: Ref<boolean>;
    patch_layer: Ref<number>;
    patch_offset: Ref<number>;
    run: Ref<Run | undefined>;
    selected_pass: Ref<number>;
    selected_layer: Ref<number>;
    current: ComputedRef<Pass | undefined>;
    frame: ComputedRef<Frame | undefined>;
    active: ComputedRef<Pass | undefined>;
}
export interface State extends Studies, Parameters, Connection, History {
    reference: Ref<Run | undefined>;
    sequence: Ref<number>;
    mode: Ref<number>;
    initial: Ref<string>;
    guess_layer: Ref<number>;
    prediction: Ref<string>;
}
function studies(): Studies {
    return {
        inventory: shallowRef<Inventory>(),
        live_overfit: ref(false),
        live_geometry: ref(false),
        watch_config: ref<WatchConfig>({ layer: 0, neuron: 0, threshold: null }),
        lab_pending: ref(false),
        lab_error: ref(""),
        lab_signal: shallowRef<LabSignal>(),
        geometry_signal: shallowRef<GeometryResult>(),
        live_studies: ref(false),
        study_results: shallowRef<Partial<Record<Study, unknown>>>({}),
        lab_owner: ref<string>(""),
    };
}
function parameters(): Parameters {
    return {
        prompt: ref(examples[0].prompt),
        limit: ref(DEFAULTS.limit),
        delay: ref(DEFAULTS.delay),
        points: ref<number[]>([]),
        disabled_layer: ref(0),
        disabled_head: ref(0),
        auto: ref(false),
        follow: ref(true),
    };
}
function connection(): Connection {
    return {
        status: ref("Подключение к модели…"),
        connected: ref(false),
        busy: ref(false),
        paused: ref(false),
        stopping: ref(false),
        model: ref("Qwen2.5"),
        layer_count: ref(DEFAULTS.layers),
        head_count: ref(DEFAULTS.heads),
        width: ref(DEFAULTS.width),
        neurons: ref(DEFAULTS.neurons),
        vocab: ref(0),
    };
}
function history(): History {
    const run = ref<Run>();
    const offset = ref(0);
    const layer = ref(1);
    const current = computed(() => run.value?.passes[offset.value]);
    const frame = computed(() => current.value?.layers[layer.value - 1]);
    const active = computed(() => run.value?.passes.at(-1));
    return {
        head: ref(1),
        snapshot: shallowRef<Snapshot | null>(),
        inspecting: ref(false),
        patch_layer: ref(0),
        patch_offset: ref(0),
        run,
        selected_pass: offset,
        selected_layer: layer,
        current,
        frame,
        active,
    };
}
export function state(): State {
    return {
        ...studies(),
        ...parameters(),
        ...connection(),
        ...history(),
        reference: ref<Run>(),
        sequence: ref(0),
        mode: ref(0),
        initial: ref("before"),
        guess_layer: ref(0),
        prediction: ref(""),
    };
}

export type Send = (action: string, extra?: object) => void;
