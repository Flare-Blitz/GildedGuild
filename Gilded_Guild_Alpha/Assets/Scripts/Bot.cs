using System;
using Unity.InferenceEngine;
using UnityEngine;

/// <summary>
/// Runs an assigned ONNX model and ranks the game's action indices by score.
/// Each Bot component maintains its own model and inference worker.
/// </summary>
public class Bot : MonoBehaviour
{
    [SerializeField] private ModelAsset modelAsset;
    [SerializeField] private CommandAcceptor commandAcceptor;

    private Model runtimeModel;
    private Worker worker;
    private float[] lastActionScores;

    public float[] LastActionScores => lastActionScores;

    /// <summary>
    /// Returns action indices from highest model score to lowest.
    /// The caller is responsible for checking legality before using an action.
    /// </summary>
    public int[] GetRankedActionIndices(float[] board)
    {
        if (modelAsset == null)
        {
            throw new InvalidOperationException("Assign an ONNX ModelAsset to this Bot.");
        }

        if (board == null || board.Length != BoardEncoder.StateSize)
        {
            throw new ArgumentException(
                $"Board input must contain exactly {BoardEncoder.StateSize} values.",
                nameof(board));
        }

        EnsureWorker();

        Tensor<float> input = new Tensor<float>(
            new TensorShape(BoardEncoder.TensorBatchSize, BoardEncoder.StateSize),
            board);
        Tensor<float> output = null;

        try
        {
            worker.Schedule(input);
            output = worker.PeekOutput() as Tensor<float>;
            if (output == null)
            {
                throw new InvalidOperationException("The ONNX model did not return a float tensor.");
            }

            lastActionScores = output.DownloadToArray();
            if (lastActionScores.Length != ActionIndexMap.ActionCount)
            {
                throw new InvalidOperationException(
                    $"The ONNX model returned {lastActionScores.Length} scores; " +
                    $"expected {ActionIndexMap.ActionCount} action scores.");
            }

            return RankScores(lastActionScores);
        }
        finally
        {
            output?.Dispose();
            input.Dispose();
        }
    }

    /// <summary>
    /// Maps the given action index to the command string expected by CommandAcceptor.
    /// </summary>
    public string GetActionString(int actionIndex)
    {
        return ActionIndexMap.GetActionString(actionIndex);
    }

    /// <summary>
    /// Sends a selected action index to the assigned command acceptor.
    /// The caller should select a legal action from GetRankedActionIndices first.
    /// </summary>
    public void SendActionToCommandAcceptor(int actionIndex)
    {
        if (commandAcceptor == null)
        {
            throw new InvalidOperationException("Assign a CommandAcceptor to this Bot.");
        }

        commandAcceptor.CommandAccept(ActionIndexMap.GetActionString(actionIndex));
    }

    private void EnsureWorker()
    {
        if (runtimeModel == null)
        {
            runtimeModel = ModelLoader.Load(modelAsset);
        }

        if (worker == null)
        {
            worker = new Worker(runtimeModel, BackendType.GPUCompute);
        }
    }

    private static int[] RankScores(float[] scores)
    {
        int[] indices = new int[scores.Length];
        for (int i = 0; i < indices.Length; i++)
        {
            indices[i] = i;
            if (float.IsNaN(scores[i]) || float.IsInfinity(scores[i]))
            {
                throw new InvalidOperationException(
                    $"The ONNX model returned a non-finite score at action index {i}.");
            }
        }

        Array.Sort(indices, (left, right) =>
        {
            int scoreOrder = scores[right].CompareTo(scores[left]);
            return scoreOrder != 0 ? scoreOrder : left.CompareTo(right);
        });

        return indices;
    }

    private void OnDestroy()
    {
        worker?.Dispose();
        worker = null;
    }
}
