using System;
using System.Collections.Generic;

/// <summary>
/// Maps model output indices to action command strings.
/// Ordering mirrors Game._generate_all_actions in game.py.
/// </summary>
public static class ActionIndexMap
{
    public const int ActionCount = 45;

    private static readonly string[] ActionStrings = CreateActionStrings();

    public static string GetActionString(int actionIndex)
    {
        if ((uint)actionIndex >= ActionStrings.Length)
        {
            throw new ArgumentOutOfRangeException(
                nameof(actionIndex),
                $"Action index must be between 0 and {ActionStrings.Length - 1}.");
        }

        return ActionStrings[actionIndex];
    }

    public static bool TryGetActionString(int actionIndex, out string action)
    {
        if ((uint)actionIndex < ActionStrings.Length)
        {
            action = ActionStrings[actionIndex];
            return true;
        }

        action = null;
        return false;
    }

    private static string[] CreateActionStrings()
    {
        var actions = new List<string>(ActionCount);
        char[] colors = { 'W', 'U', 'B', 'R', 'G' };

        foreach (char color in colors)
        {
            actions.Add(new string(color, 2));
        }

        for (int i = 0; i < colors.Length; i++)
        {
            for (int j = i + 1; j < colors.Length; j++)
            {
                for (int k = j + 1; k < colors.Length; k++)
                {
                    actions.Add(new string(new[] { colors[i], colors[j], colors[k] }));
                }
            }
        }

        for (int level = 1; level <= 3; level++)
        {
            for (int row = 1; row <= 4; row++)
            {
                actions.Add($"PL{level}{row}");
            }
        }

        for (int row = 1; row <= 3; row++)
        {
            actions.Add($"PH{row}");
        }

        for (int level = 1; level <= 3; level++)
        {
            for (int row = 0; row <= 4; row++)
            {
                actions.Add($"EL{level}{row}");
            }
        }

        if (actions.Count != ActionCount)
        {
            throw new InvalidOperationException(
                $"Action map contains {actions.Count} entries; expected {ActionCount}.");
        }

        return actions.ToArray();
    }
}
