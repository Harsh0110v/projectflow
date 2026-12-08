import type {
    Task,
    TaskPriority,
} from "../types/task";


const priorityOrder: Record<TaskPriority, number> = {

    high: 1,

    medium: 2,

    low: 3,

};


export function sortTasks(tasks: Task[]): Task[] {

    return [...tasks].sort((first, second) => {

        const priorityDifference =
            priorityOrder[first.priority] -
            priorityOrder[second.priority];

        if (priorityDifference !== 0) {

            return priorityDifference;

        }

        if (first.deadline && second.deadline) {

            const deadlineDifference =
                first.deadline.localeCompare(
                    second.deadline
                );

            if (deadlineDifference !== 0) {

                return deadlineDifference;

            }

        }

        if (first.deadline && !second.deadline) {

            return -1;

        }

        if (!first.deadline && second.deadline) {

            return 1;

        }

        return first.id - second.id;

    });

}