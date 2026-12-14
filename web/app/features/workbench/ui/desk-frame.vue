<script setup lang="ts">
import { computed } from "vue";

import AppNavigation from "../../../components/app-navigation.vue";
import StudyWorkspace from "../../../components/study-workspace.vue";
import RunToolbar from "../../debugger/ui/controls/run-toolbar.vue";
import TraceSetup from "../../debugger/ui/controls/trace-setup.vue";
import TraceViews from "../../debugger/ui/trace-views.vue";
import HelpOverlay from "../../tutorial/ui/help-overlay.vue";
import { install, vLayout } from "../model/studio";
import StudioDock from "./studio-dock.vue";
import StudioHeader from "./studio-header.vue";
import TerminalBar from "./terminal-bar.vue";

const { enabled, layout } = install();
const sizing = computed(() => ({ ...layout }));
</script>
<template>
    <div :class="{ frame: enabled }">
        <TerminalBar />
        <HelpOverlay />
        <main v-layout="sizing" :class="{ desk: enabled }">
            <AppNavigation />
            <StudioHeader v-if="enabled" />
            <StudyWorkspace />
            <template v-if="!enabled"><TraceSetup /><RunToolbar /></template>
            <StudioDock />
            <TraceViews />
        </main>
    </div>
</template>
<style scoped>
.frame {
    display: flex;
    flex-direction: column;
    min-block-size: 40rem;
    block-size: 100dvh;
}
.desk {
    display: flex;
    flex-direction: column;
    flex: 1;
    margin: 0;
    min-block-size: 0;
    max-inline-size: none;
    padding: 0;
    font-size: 0.875rem;
}
.desk :deep(.dock) {
    order: 1;
}
.desk :deep(.toolbar) {
    position: static;
    margin: 0;
    border: 0;
    padding: 0;
    gap: 0.375rem;
    box-shadow: none;
}
.desk :deep(button:not(.links button, .hint, .layer button)) {
    padding: 0.375rem 0.5625rem;
}
.desk :deep(h2) {
    font-size: 1.0625rem;
}
.desk :deep(dialog) {
    inline-size: min(44rem, 94vw);
    max-block-size: 90dvh;
    padding: 1rem;
    color: var(--color-ink);
    background: var(--color-paper);
    border: 1px solid var(--color-edge);
    border-radius: 0.75rem;
    box-shadow: var(--shadow-sticky);
}
.desk :deep(dialog::backdrop) {
    background: rgb(0 0 0 / 40%);
}
.desk :deep(.workspace) {
    --left: min(22vw, var(--tree));
    --right: min(38vw, var(--inspector));
    background: var(--color-bg);
    grid-template-columns: var(--left) minmax(0, 1fr) var(--right);
    grid-template-rows: minmax(0, 1fr);
    gap: 0;
    align-items: stretch;
    flex: 1;
    min-block-size: 16rem;
}
.desk :deep(.workspace:not(.tree)) {
    --left: 0px;
}
.desk :deep(.workspace:not(.detail)) {
    --right: 0px;
}
.desk :deep(.pane) {
    min-inline-size: 0;
    overflow: auto;
    outline-offset: -3px;
}
.desk :deep(.explorer) {
    grid-column: 1;
    border-inline-end: 1px solid var(--color-edge);
}
.desk :deep(.document) {
    grid-column: 2;
    padding: 0.75rem;
}
.desk :deep(.document > div) {
    zoom: var(--scale, 100%);
}
.desk :deep(.inspector) {
    grid-column: 3;
    border-inline-start: 1px solid var(--color-edge);
}
.desk :deep(.workspace section) {
    margin: 0;
    padding: 0.875rem;
}
.desk :deep(.explorer),
.desk :deep(.inspector) {
    background: var(--color-paper);
    border-radius: 0;
}
.desk :deep(.explorer > section) {
    padding-inline: 0.5rem;
}
.desk :deep(.explorer > section),
.desk :deep(.inspector > section) {
    border: 0;
}
.desk :deep(.stages) {
    grid-template-columns: 1fr;
}
.desk :deep(.document .path) {
    grid-template-columns: repeat(4, minmax(0, 1fr));
}
.desk :deep(.document section + section) {
    margin-block-start: 0.75rem;
}
@media (width <= 66rem) {
    .desk :deep(.workspace) {
        display: block;
        position: relative;
    }
    .desk :deep(.workspace .pane) {
        block-size: 100%;
    }
    .desk :deep(.tree .document),
    .desk :deep(.detail .document) {
        display: none;
    }
    .desk :deep(.document) {
        padding: 0.375rem;
    }
}
@media (width <= 40rem) {
    .frame {
        block-size: auto;
        min-block-size: 100dvh;
    }
    .desk :deep(.workspace) {
        flex: none;
        block-size: 75dvh;
    }
    .desk :deep(button:not(.links button, .hint, .layer button)) {
        padding: 0.375rem;
        font-size: 0.8125rem;
    }
    .desk :deep(.path button),
    .desk :deep(.strand button) {
        padding-inline: 0.125rem;
        font-size: 0.75rem;
    }
    .desk :deep(.workspace section) {
        padding: 0.625rem;
    }
}
main :deep(h2:has(> .hint)),
main :deep(h3:has(> .hint)) {
    display: flex;
    align-items: center;
    gap: 0.25rem;
}
main :deep(label:has(> input[type="checkbox"])) {
    display: inline-flex;
    align-items: center;
    min-block-size: 2rem;
    cursor: pointer;
    gap: 0.25rem;
}
@supports (appearance: base-select) {
    @media (pointer: fine) and (forced-colors: none) {
        main :deep(select),
        main :deep(select::picker(select)) {
            appearance: base-select;
        }
        main :deep(select) {
            display: inline-flex;
            align-items: center;
            vertical-align: middle;
        }
        main :deep(select::picker-icon),
        main :deep(option::checkmark) {
            display: none;
        }
        main :deep(select::picker(select)) {
            padding: 0.25rem;
            margin-block: 0.25rem;
            max-block-size: min(45dvh, 22rem);
            max-inline-size: calc(100vw - 1rem);
            overflow: auto;
            font: 0.875rem/1.5 var(--font-body);
            color: var(--color-ink);
            background: var(--color-paper);
            border: 1px solid var(--color-edge);
            border-radius: 0.5rem;
            box-shadow: 0 0.5rem 1.5rem color-mix(in srgb, var(--color-ink) 15%, transparent);
        }
        main :deep(option) {
            padding: 0.5rem 0.75rem;
            border-radius: 0.25rem;
            white-space: normal;
            overflow-wrap: anywhere;
        }
        main :deep(option:checked) {
            color: var(--color-action);
            font-weight: 600;
            background: var(--color-wash);
            box-shadow: inset 3px 0 var(--color-action);
        }
        main :deep(option:focus-visible) {
            outline-offset: -2px;
        }
        @media (hover: hover) {
            main :deep(option:enabled:not(:checked):hover),
            main :deep(option:enabled:not(:checked):focus-visible) {
                background: var(--color-bg);
            }
        }
    }
}
</style>
