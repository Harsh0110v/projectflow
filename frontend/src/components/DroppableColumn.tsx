import type { ReactNode } from "react";

import { useDroppable } from "@dnd-kit/core";


interface DroppableColumnProps {

    columnId: number;

    disabled?: boolean;

    children: ReactNode;

}


export default function DroppableColumn({

    columnId,
    disabled = false,
    children,

}: DroppableColumnProps) {

    const {
        setNodeRef,
        isOver,
    } = useDroppable({

        id: `column-${columnId}`,

        data: {
            type: "column",
            columnId,
        },

        disabled,

    });


    return (

        <div
            ref={setNodeRef}
            className={`shrink-0 rounded-xl transition-colors ${
                isOver
                    ? "bg-blue-100 ring-2 ring-blue-500"
                    : ""
            }`}
        >

            {children}

        </div>

    );

}