import type { ReactNode } from "react";

import { useDraggable } from "@dnd-kit/core";


interface DraggableTaskProps {

    taskId: number;
    disabled?: boolean;
    children: ReactNode;

}


export default function DraggableTask({

    taskId,
    disabled = false,
    children,

}: DraggableTaskProps) {

    const {
        attributes,
        listeners,
        setNodeRef,
        setActivatorNodeRef,
        isDragging,
    } = useDraggable({

        id: `task-${taskId}`,

        data: {
            type: "task",
            taskId,
        },

        disabled,

    });


    return (

        <div
            ref={setNodeRef}
            className={`relative ${
                isDragging ? "opacity-30" : "opacity-100"
            }`}
        >

            {!disabled && (

                <button
                    ref={setActivatorNodeRef}
                    type="button"
                    {...attributes}
                    {...listeners}
                    aria-label="Drag task"
                    className="mb-1 w-full cursor-grab touch-none rounded border border-slate-200 bg-white py-1 text-xs text-slate-500 hover:bg-slate-50 active:cursor-grabbing"
                >

                    ⠿ Drag task

                </button>

            )}

            {children}

        </div>

    );

}