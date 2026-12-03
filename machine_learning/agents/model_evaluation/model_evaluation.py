"""This generates plot graphs for the overall evaluations of the model.
Here is a compiled list of graphs being generated:

- Winrate of timmy against 1, 2, and 3 random bots, with the target winrate
- Winrate of all 5 bots models against 1, 2, and 3 random bots.
- Winrate of all 5 bots against combinations of the other model bots
- Average turn count of games won for all bots against model combinations
- Average turn count of games won, for all bots
- Average points earned on the final turn against model combinations
- """

import os
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
import matplotlib.pyplot as plt

from machine_learning.agents.ml_policy import QNetworkPolicy
from machine_learning.game_files.components import Player
from machine_learning.game_files.game import Game

@dataclass
class ModelResults:
    """Stores the results of a model evaluation."""
    evaluation_label: str
    winrate: float
    drawrate: float
    avg_turn_count: float
    final_turn_points: float

class ModelEvaluation:
    """Creates plots for the overall evaluations of the models."""

    # A list of all models being trained, to be evaluated.
    model_names = ["timmy_model", "quentin_model", "steve_model", "johnny_model", "spike_model"]

    def __init__(self, game_count: int = 5000):
        self.folder_path = Path(__file__).parent / 'Graphs'
        if not os.path.exists(self.folder_path):
            os.makedirs(self.folder_path)

        self._game_count = game_count
        self.result_dictionary = {}

    def _opponent_combinations(
        self,
        evaluated_model_name: str,
        opponent_count: int,
    ) -> list[list[Player]]:
        """Build opponent combinations that cycle across the five model bots."""
        opponent_names = [
            model_name
            for model_name in self.model_names
            if model_name != evaluated_model_name
        ]
        return [
            [
                Player(
                    name=f"{model_name}#{index + 1}",
                    is_human=False,
                    policy=QNetworkPolicy.from_file(model_name),
                )
                for index, model_name in enumerate(opponent_combination)
            ]
            for opponent_combination in combinations(opponent_names, opponent_count)
        ]

    def run(self):
        """Run the evaluation of all models and generate the plots."""
        self.result_dictionary = self.evaluate_all_models()

        self.generate_plots()

    def evaluate_all_models(self):
        """Evaluate all models by running a series of games
        Return a result dictionary that stores the evaluation results of each
        evaluation for each of the 5 models."""

        result_dict = {}

        for model_name in self.model_names:
            result_dict[model_name] = {}
            model = Player(name=model_name,
                is_human=False,
                policy=QNetworkPolicy.from_file(model_name))
            result_dict[model_name]["2p_vs_random"] = self.evaluate_model([model,
                Player(name="random_bot", is_human=False)],
                "2p_vs_random")
            result_dict[model_name]["3p_vs_random"] = self.evaluate_model([model,
                Player(name="random_bot", is_human=False),
                Player(name="random_bot", is_human=False)],
                "3p_vs_random")
            result_dict[model_name]["4p_vs_random"] = self.evaluate_model([model,
                Player(name="random_bot", is_human=False),
                Player(name="random_bot", is_human=False),
                Player(name="random_bot", is_human=False)],
                "4p_vs_random")
            result_dict[model_name]["2p_vs_models"] = self.evaluate_model(
                [model],
                "2p_vs_models",
                opponent_combinations=self._opponent_combinations(model_name, 1),
            )
            result_dict[model_name]["3p_vs_models"] = self.evaluate_model(
                [model],
                "3p_vs_models",
                opponent_combinations=self._opponent_combinations(model_name, 2),
            )
            result_dict[model_name]["4p_vs_models"] = self.evaluate_model(
                [model],
                "4p_vs_models",
                opponent_combinations=self._opponent_combinations(model_name, 3),
            )
        return result_dict

    def evaluate_model(
        self,
        players: list[Player],
        evaluation_label: str,
        opponent_combinations: list[list[Player]] | None = None,
    ) -> ModelResults:
        """Plays a bunch of games with the given player objects
        and reutrns the evaluation results of the first player bot
        Returns: winrate, drawrate, average turn count of wins,
        and points scored on the final turn of wins."""

        wins = 0
        draws = 0
        turns = 0
        final_turn_points = 0
        for game_index in range(self._game_count):
            game_players = players
            if opponent_combinations:
                game_players = [
                    players[0],
                    *opponent_combinations[game_index % len(opponent_combinations)],
                ]

            game = Game(game_players)
            result = game.play()
            if result is not None and result.name == game_players[0].name:
                wins += 1
                turns += game.board.turn_count
                final_turn_points += game.board.players[0].points_this_turn
            elif result is None:
                draws += 1

            for player in game_players:
                player.reset()

        return ModelResults(
            evaluation_label=evaluation_label,
            winrate=wins / self._game_count,
            drawrate=draws / self._game_count,
            avg_turn_count=turns / wins if wins > 0 else 0,
            final_turn_points=final_turn_points / wins if wins > 0 else 0
        )

    def generate_plots(self):
        """Generate plots based on the evaluation results stored in self.result_dictionary."""

        # Barchart of winrate of Timmy vs random bots
        self.generate_winrate_chart("Timmy vs Random Bots", ["Timmy"],
            [self.result_dictionary["timmy_model"]["2p_vs_random"].winrate],
            [self.result_dictionary["timmy_model"]["3p_vs_random"].winrate],
            [self.result_dictionary["timmy_model"]["4p_vs_random"].winrate])

        # Barchart of all models winrates vs bots
        two_p_winrates = []
        three_p_winrates = []
        four_p_winrates = []
        for _, result_list in self.result_dictionary.items():
            two_p_winrates.append(result_list["2p_vs_random"].winrate)
            three_p_winrates.append(result_list["3p_vs_random"].winrate)
            four_p_winrates.append(result_list["4p_vs_random"].winrate)

        self.generate_winrate_chart("All Models vs Random Bots", self.model_names,
            two_p_winrates, three_p_winrates, four_p_winrates)

        # Barchart of all models average win turn counts vs random bots
        two_p_turn_counts = [
            result_list["2p_vs_random"].avg_turn_count
            for result_list in self.result_dictionary.values()
        ]
        three_p_turn_counts = [
            result_list["3p_vs_random"].avg_turn_count
            for result_list in self.result_dictionary.values()
        ]
        four_p_turn_counts = [
            result_list["4p_vs_random"].avg_turn_count
            for result_list in self.result_dictionary.values()
        ]

        self.generate_turn_count_chart(
            self.model_names,
            two_p_turn_counts,
            three_p_turn_counts,
            four_p_turn_counts,
            "Average Turn Count for Win Vs. Random Bots",
            "Average Turn Count vs. Random Bots",
        )

        # Barchart of all models final turn points average vs random bots
        two_p_final_turn_points = [
            result_list["2p_vs_random"].final_turn_points
            for result_list in self.result_dictionary.values()
        ]
        three_p_final_turn_points = [
            result_list["3p_vs_random"].final_turn_points
            for result_list in self.result_dictionary.values()
        ]
        four_p_final_turn_points = [
            result_list["4p_vs_random"].final_turn_points
            for result_list in self.result_dictionary.values()
        ]

        self.generate_final_turn_points_avg_chart(
            self.model_names,
            two_p_final_turn_points,
            three_p_final_turn_points,
            four_p_final_turn_points,
            "Final Turn Points Average for Win Vs. Random Bots",
            "Final Turn Points Average vs. Random Bots",
        )

        # Barchart of all models winrates vs combinations of model bots
        two_p_winrates = []
        three_p_winrates = []
        four_p_winrates = []
        for result_list in self.result_dictionary.values():
            two_p_winrates.append(result_list["2p_vs_models"].winrate)
            three_p_winrates.append(result_list["3p_vs_models"].winrate)
            four_p_winrates.append(result_list["4p_vs_models"].winrate)

        self.generate_winrate_chart("All Models vs Model Combinations", self.model_names,
            two_p_winrates, three_p_winrates, four_p_winrates)

        # Barchart of all models average win turn counts vs model combinations
        two_p_turn_counts = []
        three_p_turn_counts = []
        four_p_turn_counts = []
        for result_list in self.result_dictionary.values():
            two_p_turn_counts.append(result_list["2p_vs_models"].avg_turn_count)
            three_p_turn_counts.append(result_list["3p_vs_models"].avg_turn_count)
            four_p_turn_counts.append(result_list["4p_vs_models"].avg_turn_count)

        self.generate_turn_count_chart(self.model_names,
            two_p_turn_counts, three_p_turn_counts, four_p_turn_counts)

        # Barchart of all models final turn points average vs model combinations
        two_p_final_turn_points_avg = []
        three_p_final_turn_points_avg = []
        four_p_final_turn_points_avg = []
        for result_list in self.result_dictionary.values():
            two_p_final_turn_points_avg.append(result_list["2p_vs_models"].final_turn_points)
            three_p_final_turn_points_avg.append(result_list["3p_vs_models"].final_turn_points)
            four_p_final_turn_points_avg.append(result_list["4p_vs_models"].final_turn_points)

        self.generate_final_turn_points_avg_chart(self.model_names,
            two_p_final_turn_points_avg,
            three_p_final_turn_points_avg,
            four_p_final_turn_points_avg)

    def generate_winrate_chart(self,
        title,
        names: list[str],
        two_p_winrates: list[float],
        three_p_winrates: list[float],
        four_p_winrates: list[float]):
        """Generates a grouped barchart for winrate of the models against 2, 3, and 4 players."""
        winrates = {
            '2 Players': two_p_winrates,
            '3 Players': three_p_winrates,
            '4 Players': four_p_winrates
        }

        _, ax = plt.subplots(layout='constrained', figsize=(8, 6))

        res = ax.grouped_bar(winrates, tick_labels=names, group_spacing=1)
        for container in res.bar_containers:
            ax.bar_label(container, padding=3, fmt='%.2f')

        # Add some text for labels, title, etc.
        ax.set_ylabel('Winrate')
        ax.set_title(title)
        ax.legend(loc='lower center',
            bbox_to_anchor=(0.5, 1.02),
            ncol=3,
            frameon=False)
        ax.set_ylim(0, 1.1)

        plt.tight_layout()
        plt.savefig(os.path.join(self.folder_path, (title + ".png")))

    def generate_turn_count_chart(self,
        names: list[str],
        two_p_turn_counts: list[float],
        three_p_turn_counts: list[float],
        four_p_turn_counts: list[float],
        title: str = "Average Turn Count for Win Vs. Model Combinations",
        filename: str = "Average Turn Count vs. Model Combinations",
    ):
        """Generates a grouped barchart for turn count of the models against 2, 3, and 4 players."""
        turn_counts = {
            '2 Players': two_p_turn_counts,
            '3 Players': three_p_turn_counts,
            '4 Players': four_p_turn_counts,
        }

        _, ax = plt.subplots(layout='constrained', figsize=(8, 6))

        res = ax.grouped_bar(turn_counts, tick_labels=names, group_spacing=1)
        for container in res.bar_containers:
            ax.bar_label(container, padding=3, fmt='%.2f')

        # Add some text for labels, title, etc.
        ax.set_ylabel('Average Turn Count')
        ax.set_title(title)
        ax.legend(loc='lower center',
                    bbox_to_anchor=(0.5, 1.02),
                    ncol=3,
                    frameon=False)
        ax.set_ylim(25, 40)

        plt.savefig(os.path.join(self.folder_path, f"{filename}.png"))

    def generate_final_turn_points_avg_chart(self,
        names: list[str],
        two_p_final_turn_points_avg: list[float],
        three_p_final_turn_points_avg: list[float],
        four_p_final_turn_points_avg: list[float],
        title: str = "Final Turn Points Average for Win Vs. Model Combinations",
        filename: str = "Final Turn Points Average vs. Model Combinations",
    ):
        """Generates a grouped barchart for final turn points average
        of the models against 2, 3, and 4 players."""
        final_turn_points_avg = {
            '2 Players': two_p_final_turn_points_avg,
            '3 Players': three_p_final_turn_points_avg,
            '4 Players': four_p_final_turn_points_avg,
        }

        _, ax = plt.subplots(layout='constrained', figsize=(8, 6))

        res = ax.grouped_bar(final_turn_points_avg, tick_labels=names, group_spacing=1)
        for container in res.bar_containers:
            ax.bar_label(container, padding=3, fmt='%.2f')

        # Add some text for labels, title, etc.
        ax.set_ylabel('Final Turn Points Average')
        ax.set_title(title)
        ax.legend(loc='lower center',
                    bbox_to_anchor=(0.5, 1.02),
                    ncol=3,
                    frameon=False)

        plt.savefig(os.path.join(self.folder_path, f"{filename}.png"))


if __name__ == "__main__":
    evaluation = ModelEvaluation()
    evaluation.run()
