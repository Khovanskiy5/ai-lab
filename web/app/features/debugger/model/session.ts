import {
    computed,
    type ComputedRef,
    inject,
    type InjectionKey,
    provide,
    type Ref,
    ref,
    watch,
} from "vue";

import type { Pass } from "../../../contracts/trace";
import {
    panel,
    resolve,
    screens,
    section,
    sections,
    type Study,
} from "../../../contracts/workspace";
import { actions, commands } from "./commands";
import { events } from "./events";
import { changes, selection, snapshots } from "./selection";
import { type State, state } from "./state";
import { transport } from "./transport";

const TUTORIAL_LAYER = 23;
interface Navigation {
    group: ComputedRef<number>;
    last_modes: Ref<number[]>;
    study: ComputedRef<Study | undefined>;
    trace_mode: ComputedRef<boolean>;
}
interface Display {
    cursor: ComputedRef<number>;
    ready: ComputedRef<boolean>;
    previous: ComputedRef<Pass | undefined>;
    prepare: () => void;
    toggle: (i: number) => void;
}
type Session = State &
    Navigation &
    Display &
    ReturnType<typeof selection> &
    ReturnType<typeof commands> &
    ReturnType<typeof actions>;
function reset(state: State): void {
    const { mode, inspecting, reference, prediction, guess_layer: guess } = state;
    watch(mode, (next, previous) => {
        if (next !== resolve("debug") || previous === resolve("network")) {
            inspecting.value = false;
        }
    });
    watch(reference, (next) => {
        if (!next) {
            prediction.value = "";
            guess.value = 0;
        }
    });
}
function navigation(state: State): Navigation {
    const { mode } = state;
    reset(state);
    mode.value = resolve(new URLSearchParams(location.search).get("lesson"));
    const group = computed(() => section(mode.value));
    const recent = ref(sections.map((section) => section.modes[0] ?? 0));
    recent.value[group.value] = mode.value;
    const study = computed(() => panel(mode.value));
    watch(mode, (next) => {
        recent.value[section(next)] = next;
        const url = new URL(location.href);
        url.searchParams.set("lesson", screens[next]?.slug ?? "intro");
        history.replaceState(history.state, "", url);
    });
    const tracing = computed(
        () => mode.value === resolve("intro") || group.value === section(resolve("debug")),
    );
    return { group, last_modes: recent, study, trace_mode: tracing };
}
function display(state: State): Display {
    const { active, reference, selected_pass: offset, points, limit } = state;
    const cursor = computed(() => active.value?.layers.length ?? 0);
    const ready = computed(
        () =>
            state.connected.value &&
            !state.busy.value &&
            !state.lab_pending.value &&
            Boolean(state.prompt.value.trim()),
    );
    const previous = computed(() => reference.value?.passes[offset.value]);

    function prepare(): void {
        points.value = [TUTORIAL_LAYER];
        limit.value = 1;
    }
    function toggle(i: number): void {
        points.value = points.value.includes(i)
            ? points.value.filter((n) => n !== i)
            : [...points.value, i];
    }
    return { cursor, ready, previous, prepare, toggle };
}
function create(): Session {
    const data = state();
    const view = selection(data);
    const send = transport(data, (event) => {
        receive(event);
    });
    const run = commands(data, send, view.jump);
    const receive = events(data, run.finish, view.jump);
    changes(data, send);
    snapshots(data, send);
    return {
        ...data,
        ...navigation(data),
        ...display(data),
        ...view,
        ...run,
        ...actions(data, send),
    };
}
const protocol: InjectionKey<Session> = Symbol("trace");
export function install(): void {
    const context = create();
    provide(protocol, context);
}
export function session(): Session {
    const context = inject(protocol);
    if (!context) {
        throw new Error("Вне сеанса отладчика.");
    }
    return context;
}
