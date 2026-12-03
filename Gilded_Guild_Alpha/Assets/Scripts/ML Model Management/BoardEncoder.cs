using System;
using Unity.InferenceEngine;

// Note: This still needs to be tested to verify it works.

/// <summary>
/// Encodes the current Unity board state using the ML_STATE_ENCODING contract.
/// The returned tensor is owned by the caller and must be disposed after inference.
/// </summary>
public static class BoardEncoder
{
    public const int StateSize = 463;
    public const int TensorBatchSize = 1;
    public const int CardSize = 15;
    public const int MarketCardCount = 12;
    public const int NobleSize = 7;
    public const int NobleSlotCount = 5;
    public const int PlayerSize = 58;
    public const int PlayerSlotCount = 4;

    public const int PlayerCountOffset = 0;
    public const int StartingPositionOffset = 3;
    public const int BankOffset = 7;
    public const int DeckOffset = 13;
    public const int MarketOffset = 16;
    public const int NobleOffset = 196;
    public const int PlayersOffset = 231;

    private const float MaxBankColoredGems = 7f;
    private const float MaxGold = 5f;
    private const float MaxDeckCards = 40f;

    /// <summary>
    /// Encodes the available board state into a tensor shaped (1, 463).
    /// Unavailable noble and player state remains zero until the game model exposes it.
    /// </summary>
    public static Tensor<float> EncodeTensor(
        ConfirmButton bankSource,
        CardCount[] deckSources,
        CardSelectionManager[] marketSources,
        int? playerCount = null,
        int? startingPlayerPosition = null,
        float goldBankCount = 0f)
    {
        float[] state = EncodeState(
            bankSource,
            deckSources,
            marketSources,
            playerCount,
            startingPlayerPosition,
            goldBankCount);

        return new Tensor<float>(new TensorShape(TensorBatchSize, StateSize), state);
    }

    /// <summary>
    /// Encodes the available board state into the one-dimensional 463-value
    /// representation described by ML_STATE_ENCODING.
    /// </summary>
    public static float[] EncodeState(
        ConfirmButton bankSource,
        CardCount[] deckSources,
        CardSelectionManager[] marketSources,
        int? playerCount = null,
        int? startingPlayerPosition = null,
        float goldBankCount = 0f)
    {
        if (bankSource == null)
        {
            throw new ArgumentNullException(nameof(bankSource));
        }

        if (deckSources == null || deckSources.Length != 3)
        {
            throw new ArgumentException("Exactly three deck sources are required.", nameof(deckSources));
        }

        if (marketSources == null || marketSources.Length != 3)
        {
            throw new ArgumentException("Exactly three market level sources are required.", nameof(marketSources));
        }

        float[] state = new float[StateSize];
        EncodePlayerCount(state, playerCount);
        EncodeStartingPosition(state, startingPlayerPosition);
        EncodeBank(state, bankSource.GetBankCounts(), goldBankCount);
        EncodeDecks(state, deckSources);
        EncodeMarket(state, marketSources);

        // Noble and player data are intentionally left as zero padding. The
        // current Unity model does not expose the corresponding board state.
        return state;
    }

    private static void EncodePlayerCount(float[] state, int? playerCount)
    {
        if (!playerCount.HasValue)
        {
            return;
        }

        if (playerCount.Value < 2 || playerCount.Value > 4)
        {
            throw new ArgumentOutOfRangeException(nameof(playerCount), "Player count must be 2, 3, or 4.");
        }

        state[PlayerCountOffset + playerCount.Value - 2] = 1f;
    }

    private static void EncodeStartingPosition(float[] state, int? startingPlayerPosition)
    {
        if (!startingPlayerPosition.HasValue)
        {
            return;
        }

        if (startingPlayerPosition.Value < 0 || startingPlayerPosition.Value >= PlayerSlotCount)
        {
            throw new ArgumentOutOfRangeException(
                nameof(startingPlayerPosition),
                "Starting-player position must be between 0 and 3.");
        }

        state[StartingPositionOffset + startingPlayerPosition.Value] = 1f;
    }

    private static void EncodeBank(float[] state, float[] bankCounts, float goldBankCount)
    {
        if (bankCounts == null || bankCounts.Length < 5)
        {
            throw new ArgumentException("The bank source must provide at least five colored gem counts.", nameof(bankCounts));
        }

        for (int color = 0; color < 5; color++)
        {
            state[BankOffset + color] = Normalize(bankCounts[color], MaxBankColoredGems);
        }

        state[BankOffset + 5] = Normalize(goldBankCount, MaxGold);
    }

    private static void EncodeDecks(float[] state, CardCount[] deckSources)
    {
        for (int level = 0; level < deckSources.Length; level++)
        {
            if (deckSources[level] == null)
            {
                throw new ArgumentException("Deck sources cannot contain null entries.", nameof(deckSources));
            }

            state[DeckOffset + level] = Normalize(deckSources[level].getCardCount(), MaxDeckCards);
        }
    }

    private static void EncodeMarket(float[] state, CardSelectionManager[] marketSources)
    {
        for (int level = 0; level < marketSources.Length; level++)
        {
            if (marketSources[level] == null)
            {
                throw new ArgumentException("Market sources cannot contain null entries.", nameof(marketSources));
            }

            for (int slot = 0; slot < 4; slot++)
            {
                int marketIndex = level * 4 + slot;
                int destination = MarketOffset + marketIndex * CardSize;
                float[] card = marketSources[level].SelectCard(slot);

                if (card == null || card.Length != CardSize)
                {
                    throw new InvalidOperationException(
                        $"Market card at level {level}, slot {slot} must contain exactly {CardSize} values.");
                }

                for (int value = 0; value < CardSize; value++)
                {
                    state[destination + value] = Clamp(card[value]);
                }
            }
        }
    }

    private static float Normalize(float value, float maximum)
    {
        return Clamp(value / maximum);
    }

    private static float Clamp(float value)
    {
        return Math.Max(0f, Math.Min(1f, value));
    }
}