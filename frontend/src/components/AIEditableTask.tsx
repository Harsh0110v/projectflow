import type { AIGeneratedTask } from "../types/aiPlanner";
import type { TaskPriority } from "../types/task";

interface Props {
  task: AIGeneratedTask;
  position: number;
  isBusy: boolean;
  canRemove: boolean;
  onChange: (task: AIGeneratedTask) => void;
  onRemove: () => void;
}

const inputClass =
  "mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm disabled:bg-gray-100";

const labelClass = "block text-sm font-medium text-gray-700";

export default function AIEditableTask({
  task,
  position,
  isBusy,
  canRemove,
  onChange,
  onRemove,
}: Props) {
  function updateField<K extends keyof AIGeneratedTask>(
    field: K,
    value: AIGeneratedTask[K],
  ) {
    onChange({ ...task, [field]: value });
  }

  return (
    <div className="space-y-4 rounded-lg border border-gray-200 bg-white p-4">
      <div className="flex items-center justify-between">
        <h4 className="font-semibold text-gray-900">
          Task {position}
        </h4>

        <button
          type="button"
          disabled={isBusy || !canRemove}
          onClick={onRemove}
          className="text-sm font-medium text-red-600 hover:text-red-800 disabled:opacity-40"
        >
          Remove
        </button>
      </div>

      <label className={labelClass}>
        Title
        <input
          className={inputClass}
          value={task.title}
          maxLength={200}
          disabled={isBusy}
          onChange={(event) =>
            updateField("title", event.target.value)
          }
        />
      </label>

      <label className={labelClass}>
        Description
        <textarea
          className={inputClass}
          value={task.description}
          rows={3}
          maxLength={2000}
          disabled={isBusy}
          onChange={(event) =>
            updateField("description", event.target.value)
          }
        />
      </label>

      <div className="grid gap-4 sm:grid-cols-2">
        <label className={labelClass}>
          Phase
          <input
            className={inputClass}
            value={task.phase}
            maxLength={100}
            disabled={isBusy}
            onChange={(event) =>
              updateField("phase", event.target.value)
            }
          />
        </label>

        <label className={labelClass}>
          Priority
          <select
            className={inputClass}
            value={task.priority}
            disabled={isBusy}
            onChange={(event) =>
              updateField(
                "priority",
                event.target.value as TaskPriority,
              )
            }
          >
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </label>
      </div>

      <label className={labelClass}>
        Priority reason
        <textarea
          className={inputClass}
          value={task.priority_reason}
          rows={2}
          maxLength={500}
          disabled={isBusy}
          onChange={(event) =>
            updateField("priority_reason", event.target.value)
          }
        />
      </label>
    </div>
  );
}
