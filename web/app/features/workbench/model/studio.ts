import {
    computed,
    type ComputedRef,
    type DirectiveBinding,
    inject,
    type InjectionKey,
    nextTick,
    onBeforeUnmount,
    provide,
    reactive,
    type Ref,
    ref,
    watch,
} from "vue";

import { resolve, section } from "../../../contracts/workspace";
import { session } from "../../debugger/model/session";
import { clamp, defaults, type Layout, load, type Panel, type Profile, save } from "./layout";

export type Tool = "result" | "history" | "log" | "notes";
interface Studio {
    layout: Layout;
    enabled: ComputedRef<boolean>;
    focused: Ref<boolean>;
    tool: Ref<Tool>;
    zoom: Ref<number>;
    visible: (area: Panel) => boolean;
    toggle: (area: Panel) => void;
    preset: (name: Profile) => void;
    reveal: () => void;
    canvas: () => void;
}
const context: InjectionKey<Studio> = Symbol("studio");
export const normal = 100;
function responsive(): Ref<boolean> {
    const media = window.matchMedia("(width <= 66rem)");
    const compact = ref(media.matches);
    function update(): void {
        compact.value = media.matches;
    }
    media.addEventListener("change", update);
    onBeforeUnmount(() => {
        media.removeEventListener("change", update);
    });
    return compact;
}
type Controls = Pick<Studio, "visible" | "toggle">;
function visibility(layout: Layout, focused: Ref<boolean>, side: Ref<Panel | undefined>): Controls {
    const compact = responsive();
    function visible(area: Panel): boolean {
        if (focused.value) {
            return false;
        }
        return compact.value && area !== "dock"
            ? side.value === area
            : layout.panels.includes(area);
    }
    function toggle(area: Panel): void {
        const wasVisible = visible(area);
        focused.value = false;
        if (compact.value && area !== "dock") {
            side.value = wasVisible ? undefined : area;
            return;
        }
        layout.panels = layout.panels.filter((name) => name !== area);
        if (!wasVisible) {
            layout.panels.push(area);
        }
    }
    return { visible, toggle };
}
function panels(
    layout: Layout,
    focused: Ref<boolean>,
): Pick<Studio, "visible" | "toggle" | "canvas" | "reveal"> {
    const side = ref<Panel>();
    const controls = visibility(layout, focused, side);
    function reveal(): void {
        if (!controls.visible("inspector")) {
            controls.toggle("inspector");
        }
        void nextTick(scroll);
    }
    function canvas(): void {
        side.value = undefined;
    }
    return { ...controls, canvas, reveal };
}
function scroll(): void {
    const panel = document.querySelector<HTMLElement>(".workspace .inspector");
    panel?.scrollTo({ top: 0 });
    panel?.scrollIntoView({ block: "nearest" });
}
export function install(): Studio {
    const { group, inspecting } = session();
    const layout = reactive(load());
    const enabled = computed(() => group.value === section(resolve("debug")));
    const focused = ref(false);
    const tool = ref<Tool>(layout.profile === "expert" ? "log" : "result");
    const zoom = ref(normal);
    const tools = panels(layout, focused);
    function preset(name: Profile): void {
        Object.assign(layout, defaults(name));
        focused.value = false;
        zoom.value = normal;
        tool.value = name === "expert" ? "log" : "result";
        tools.canvas();
    }
    watch(layout, save);

    watch(inspecting, (isActive) => {
        if (isActive && enabled.value) {
            tools.reveal();
        }
    });
    const state = { layout, enabled, focused, tool, zoom, preset, ...tools };
    provide(context, state);
    return state;
}
export function studio(): Studio {
    const state = inject(context);
    if (!state) {
        throw new Error("Рабочая среда не создана.");
    }
    return state;
}
export function vLayout(element: HTMLElement, { value }: DirectiveBinding<Layout>): void {
    element.style.setProperty("--tree", `${String(clamp("tree", value.tree))}px`);
    element.style.setProperty("--inspector", `${String(clamp("inspector", value.inspector))}px`);
    element.style.setProperty("--dock", `${String(clamp("dock", value.dock))}px`);
}
export function vScale(element: HTMLElement, { value }: DirectiveBinding<number>): void {
    element.style.setProperty("--scale", `${String(value)}%`);
}
