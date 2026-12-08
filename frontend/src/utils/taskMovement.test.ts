import { describe, expect, it } from "vitest";

import { moveTaskToColumn } from "./taskMovement";
import { sortTasks } from "./taskSorting";

import type { Task, TaskPriority } from "../types/task";


function createTask(
    id: number,
    columnId: number,
    priority: TaskPriority = "medium",
    deadline: string | null = null,
): Task {

    return {

        id,
        project_id: 1,
        column_id: columnId,
        title: `Task ${id}`,
        description: null,
        assignee_id: null,
        created_by: 1,
        priority,
        deadline,
        created_at: "2026-12-08T10:00:00",
        updated_at: "2026-12-08T10:00:00",

    };

}


describe("Task movement", () => {

    it("moves a task to another column", () => {

        const tasks = [
            createTask(1, 1),
        ];

        const result = moveTaskToColumn(tasks, 1, 2);

        expect(result[0].column_id).toBe(2);

    });


    it("does not modify the original task", () => {

        const tasks = [
            createTask(1, 1),
        ];

        moveTaskToColumn(tasks, 1, 2);

        expect(tasks[0].column_id).toBe(1);

    });


    it("does not move unrelated tasks", () => {

        const tasks = [
            createTask(1, 1),
            createTask(2, 1),
        ];

        const result = moveTaskToColumn(tasks, 1, 2);

        expect(result[0].column_id).toBe(2);

        expect(result[1].column_id).toBe(1);

    });


    it("preserves task priority and other details", () => {

        const task = createTask(
            1,
            1,
            "high",
            "2026-12-20",
        );

        const result = moveTaskToColumn(
            [task],
            1,
            2,
        );

        expect(result[0]).toEqual({

            ...task,
            column_id: 2,

        });

    });


    it("handles an unknown task ID", () => {

        const tasks = [
            createTask(1, 1),
        ];

        const result = moveTaskToColumn(tasks, 99, 2);

        expect(result).toEqual(tasks);

    });


    it("handles an empty task list", () => {

        expect(
            moveTaskToColumn([], 1, 2)
        ).toEqual([]);

    });


    it("preserves priority sorting after movement", () => {

        const tasks = [

            createTask(1, 2, "low"),

            createTask(2, 2, "medium"),

            createTask(3, 1, "high"),

        ];

        const movedTasks = moveTaskToColumn(
            tasks,
            3,
            2,
        );

        const columnTasks = sortTasks(

            movedTasks.filter(
                (task) => task.column_id === 2
            )

        );

        expect(
            columnTasks.map((task) => task.id)
        ).toEqual([3, 2, 1]);

    });


    it("preserves deadline sorting after movement", () => {

        const tasks = [

            createTask(1, 2, "high", "2026-12-20"),

            createTask(2, 1, "high", "2026-12-10"),

            createTask(3, 2, "high"),

        ];

        const movedTasks = moveTaskToColumn(
            tasks,
            2,
            2,
        );

        const columnTasks = sortTasks(

            movedTasks.filter(
                (task) => task.column_id === 2
            )

        );

        expect(
            columnTasks.map((task) => task.id)
        ).toEqual([2, 1, 3]);

    });

});