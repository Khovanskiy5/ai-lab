<script setup lang="ts">
import {
    nextTick,
    onBeforeUnmount,
    onMounted,
    ref,
    shallowRef,
    useId,
    useTemplateRef,
    watch,
} from "vue";

import { viewer } from "../../debugger/model/viewer";
import { glossary, type Topic } from "../model/glossary";
import { anchor, describe, lookup, position } from "../model/help";
import LessonReader from "./lesson-reader.vue";

const reader = useTemplateRef<InstanceType<typeof LessonReader>>("reader");
const vPopover = {
    beforeMount(node: HTMLElement): void {
        node.popover = "manual";
    },
};
const tip = useTemplateRef<HTMLElement>("tip");
const id = useId();
const entry = ref<Topic>();
const host = shallowRef<HTMLElement>(document.body);
const controller = new AbortController();
const options = { capture: true, signal: controller.signal };
const delay = 480;
const transit = 200;
let source: HTMLElement | null = null;
let timer: number | undefined;

function hide(): void {
    window.clearTimeout(timer);
    if (source) {
        describe(source, id, "delete");
    }
    tip.value?.hidePopover();
    source = null;
    entry.value = undefined;
}
function display(): void {
    const node = tip.value;
    if (!node || !source || source.getClientRects().length === 0) {
        hide();
        return;
    }
    node.showPopover();
    position(source, node);
    describe(source, id, "add");
}
function open(element: HTMLElement, key: Topic): void {
    hide();
    source = element;
    host.value = element.closest("dialog[open]") ?? document.body;
    entry.value = key;
    void nextTick(display);
}
function inside(target: EventTarget | null): boolean {
    return target instanceof Node && Boolean(tip.value?.contains(target));
}
function enter(event: PointerEvent): void {
    if (event.pointerType === "touch") {
        return;
    }
    window.clearTimeout(timer);
    const element = anchor(event.target);
    if (inside(event.target) || element === source) {
        return;
    }
    preview(element);
}
function focused(): boolean {
    return source?.matches(":focus-visible") ?? false;
}
function preview(element: HTMLElement | null): void {
    const key = element && lookup(element);
    if (element && key) {
        timer = window.setTimeout(() => {
            open(element, key);
        }, delay);
    } else if (!focused()) {
        timer = window.setTimeout(hide, transit);
    }
}
function leave(event: PointerEvent): void {
    if (inside(event.relatedTarget) || focused()) {
        return;
    }
    window.clearTimeout(timer);
    timer = window.setTimeout(hide, transit);
}
function focus(event: FocusEvent): void {
    const element = anchor(event.target);
    if (element?.matches(":focus-visible") === true) {
        const key = lookup(element);
        if (key) {
            open(element, key);
        }
    }
}
function click(event: MouseEvent): void {
    if (inside(event.target)) {
        return;
    }
    hide();
    if (event.target instanceof Element) {
        const button = event.target.closest<HTMLElement>("button.hint,button.read-term");
        const name = button && lookup(button);
        if (name) {
            reader.value?.read(name);
        }
    }
}
function keydown(event: KeyboardEvent): void {
    if (event.key === "F1" && entry.value) {
        event.preventDefault();
        reader.value?.read(entry.value);
        hide();
    }
    if (event.key === "Escape" && source) {
        event.preventDefault();
        event.stopPropagation();
        hide();
    }
}
function scroll(event: Event): void {
    if (!inside(event.target)) {
        hide();
    }
}
watch(viewer().mode, hide);
onMounted(() => {
    document.addEventListener("pointerover", enter, options);
    document.addEventListener("pointerout", leave, options);
    document.addEventListener("focusin", focus, options);
    document.addEventListener("focusout", hide, options);
    document.addEventListener("click", click, options);
    document.addEventListener("input", hide, options);
    document.addEventListener("close", hide, options);
    document.addEventListener("keydown", keydown, options);
    document.addEventListener("scroll", scroll, options);
    window.addEventListener("resize", hide, options);
});
onBeforeUnmount(() => {
    controller.abort();
    hide();
});
</script>
<template>
    <LessonReader ref="reader" />
    <Teleport :to="host">
        <div :id="id" ref="tip" v-popover class="explanation" role="tooltip">
            <template v-if="entry">
                <strong>{{ glossary[entry][0] }}</strong>
                {{ glossary[entry][1] }}
                <small>F1 — подробный разбор</small>
            </template>
        </div>
    </Teleport>
</template>
<style scoped>
.explanation {
    position: fixed;
    inset: auto;
    margin: 0;
    inline-size: min(22rem, calc(100vw - 24px));
    max-block-size: calc(100dvh - 24px);
    overflow: auto;
    padding: 0.875rem 1rem;
    font: 0.9375rem/1.5 var(--font-body);
    color: var(--color-ink);
    background: var(--color-paper);
    border: 1px solid var(--color-action);
    border-radius: 0.5rem;
    box-shadow: 0 0.5rem 1.5rem color-mix(in srgb, var(--color-ink) 15%, transparent);
}
small {
    display: block;
    margin-block-start: 0.5rem;
}
strong {
    display: block;
    margin-block-end: 0.25rem;
}
</style>
