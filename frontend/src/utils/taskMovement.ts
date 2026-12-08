import type { Task } from "../types/task";


export function moveTaskToColumn(

    tasks: Task[],
    taskId: number,
    columnId: number,

): Task[] {

    return tasks.map((task) => {

        if (task.id !== taskId) {

            return task;

        }

        return {

            ...task,

            column_id: columnId,

        };

    });

}