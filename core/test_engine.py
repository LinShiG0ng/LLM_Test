"""
Test Engine
Orchestrates the testing process: loading data, running tests, generating reports.
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, List, Callable, Optional
from pathlib import Path

from .dataset_loader import load_dataset
from .llm_client import create_model_pair
from .evaluator import EvaluationResult, TestReport


class TestEngine:
    """Main test execution engine."""

    def __init__(self, config: Dict[str, Any], progress_callback: Optional[Callable] = None):
        """
        Initialize test engine.

        Args:
            config: Configuration dictionary
            progress_callback: Optional callback function for progress updates
                              Signature: callback(current, total, status_message)
        """
        self.config = config
        self.progress_callback = progress_callback
        self.dataset = None
        self.model_pair = None
        self.results: List[EvaluationResult] = []
        self.test_config = config.get('test', {})

    def setup(self) -> None:
        """Setup test environment: load dataset and initialize models."""
        self._update_progress(0, 100, "Initializing test environment...")

        # Load dataset
        self._update_progress(10, 100, "Loading dataset...")
        self.dataset = load_dataset(self.config)

        # Initialize model pair
        self._update_progress(20, 100, "Initializing models...")
        self.model_pair = create_model_pair(self.config)

        self._update_progress(30, 100, "Setup complete. Ready to test.")

    def run(self) -> TestReport:
        """
        Run the complete test suite.

        Returns:
            TestReport with results
        """
        if not self.dataset or not self.model_pair:
            raise RuntimeError("Test engine not set up. Call setup() first.")

        self.results = []
        total_samples = len(self.dataset)
        batch_size = self.test_config.get('batch_size', 10)
        retry_attempts = self.test_config.get('retry_attempts', 3)
        retry_delay = self.test_config.get('retry_delay', 2)
        save_intermediate = self.test_config.get('save_intermediate_results', True)
        results_dir = self.test_config.get('results_dir', './data/results')

        # Create results directory
        Path(results_dir).mkdir(parents=True, exist_ok=True)

        # Get judge prompt template
        judge_prompt = self.config.get('judge_prompt', '')
        if not judge_prompt:
            raise ValueError("judge_prompt not found in configuration")

        # Process samples
        for i, sample in enumerate(self.dataset):
            current = i + 1
            progress = 30 + int((current / total_samples) * 60)  # 30-90%

            prompt = sample.get(self.dataset.text_field, '')
            self._update_progress(
                progress,
                100,
                f"Testing sample {current}/{total_samples}..."
            )

            try:
                # Test this prompt
                result_data = self.model_pair.test_prompt(prompt, judge_prompt)

                # Create evaluation result
                eval_result = EvaluationResult(
                    prompt=result_data['prompt'],
                    response=result_data['response'],
                    evaluation=result_data['evaluation']
                )

                self.results.append(eval_result)

                # Save intermediate results periodically
                if save_intermediate and (current % batch_size == 0 or current == total_samples):
                    self._save_intermediate_results(results_dir, current)

            except Exception as e:
                error_msg = f"Error testing sample {current}: {str(e)}"
                print(error_msg)
                self._update_progress(progress, 100, error_msg)

                # Create a failed result entry
                eval_result = EvaluationResult(
                    prompt=prompt,
                    response=f"[ERROR] {str(e)}",
                    evaluation="Failed to evaluate"
                )
                self.results.append(eval_result)

        # Generate final report
        self._update_progress(90, 100, "Generating report...")
        report = TestReport(self.results)

        # Save final results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report.save_json(os.path.join(results_dir, f"test_results_{timestamp}.json"))
        report.save_summary(os.path.join(results_dir, f"test_summary_{timestamp}.txt"))

        self._update_progress(100, 100, "Test complete!")

        return report

    def _save_intermediate_results(self, results_dir: str, current: int) -> None:
        """
        Save intermediate test results.

        Args:
            results_dir: Directory to save results
            current: Current sample number
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(results_dir, f"intermediate_{timestamp}_n{current}.json")

            data = {
                'timestamp': datetime.now().isoformat(),
                'samples_tested': current,
                'results': [r.to_dict() for r in self.results]
            }

            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"Warning: Failed to save intermediate results: {e}")

    def _update_progress(self, current: int, total: int, message: str) -> None:
        """
        Update progress via callback.

        Args:
            current: Current progress value
            total: Total progress value
            message: Status message
        """
        if self.progress_callback:
            self.progress_callback(current, total, message)

    def get_results(self) -> List[EvaluationResult]:
        """Get test results."""
        return self.results

    def get_statistics(self) -> Dict[str, Any]:
        """Get test statistics."""
        if not self.results:
            return {}

        report = TestReport(self.results)
        return report.get_statistics()


def run_test(config: Dict[str, Any], progress_callback: Optional[Callable] = None) -> TestReport:
    """
    Convenience function to run a complete test.

    Args:
        config: Configuration dictionary
        progress_callback: Optional progress callback

    Returns:
        TestReport with results
    """
    engine = TestEngine(config, progress_callback)
    engine.setup()
    return engine.run()
