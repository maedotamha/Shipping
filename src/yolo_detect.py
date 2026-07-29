"""
YOLO object detection for image enrichment.

Uses YOLOv8 to detect objects in downloaded images and classify images
into categories (promotional, product_display, lifestyle, other).
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
import argparse
from datetime import datetime
import csv

from ultralytics import YOLO
from PIL import Image
import cv2

from utils import setup_logger, Config, ensure_directory, get_date_string


logger = setup_logger(
    __name__,
    f"{Config.LOG_PATH}/yolo_detect_{get_date_string()}.log"
)


class YOLODetector:
    """
    Image detection using YOLOv8.

    Detects objects in images and classifies them for analytical enrichment.
    """

    def __init__(self, model_name: str = 'yolov8n', confidence: float = 0.5):
        """
        Initialize YOLO detector.

        Args:
            model_name: YOLOv8 model size (n/s/m/l/x)
            confidence: Detection confidence threshold
        """
        self.model_name = model_name
        self.confidence = confidence
        self.model = YOLO(f'{model_name}.pt')
        self.detections_count = 0
        self.processed_images = 0

        logger.info(f"Initialized YOLO detector with model: {model_name}")

    def detect_objects(self, image_path: str) -> Dict[str, Any]:
        """
        Run object detection on an image.

        Args:
            image_path: Path to image file

        Returns:
            Dictionary with detection results
        """
        try:
            # Run detection
            results = self.model.predict(
                source=image_path,
                conf=self.confidence,
                verbose=False
            )

            if not results or not results[0]:
                return {
                    'image_path': image_path,
                    'detected_objects': [],
                    'confidence_scores': [],
                    'class_names': [],
                    'detection_count': 0,
                }

            # Extract results
            result = results[0]
            detections = []

            for idx, box in enumerate(result.boxes):
                detection = {
                    'class_id': int(box.cls[0]),
                    'class_name': result.names[int(box.cls[0])],
                    'confidence': float(box.conf[0]),
                    'bbox': box.xyxy[0].tolist(),
                }
                detections.append(detection)
                self.detections_count += 1

            return {
                'image_path': image_path,
                'detected_objects': detections,
                'detection_count': len(detections),
                'class_names': [d['class_name'] for d in detections],
                'confidence_scores': [d['confidence'] for d in detections],
                'detection_timestamp': datetime.now().isoformat(),
            }

        except Exception as e:
            logger.warning(f"Detection failed for {image_path}: {str(e)}")
            return {
                'image_path': image_path,
                'detected_objects': [],
                'error': str(e),
                'detection_count': 0,
            }

    def classify_image(self, detection_result: Dict[str, Any]) -> str:
        """
        Classify image into category based on detected objects.

        Categories:
            - promotional: Contains person + product
            - product_display: Contains bottle/container, no person
            - lifestyle: Contains person, no product
            - other: Neither detected

        Args:
            detection_result: Result from detect_objects()

        Returns:
            Image category string
        """
        class_names = [d['class_name'].lower() for d in detection_result['detected_objects']]

        # Product indicators
        product_indicators = ['bottle', 'cup', 'container', 'box', 'pill', 'tablet']
        has_product = any(
            product in class_name
            for class_name in class_names
            for product in product_indicators
        )

        # Person indicators
        person_indicators = ['person', 'people', 'human']
        has_person = any(
            person in class_name
            for class_name in class_names
            for person in person_indicators
        )

        # Classify
        if has_person and has_product:
            return 'promotional'
        elif has_product and not has_person:
            return 'product_display'
        elif has_person and not has_product:
            return 'lifestyle'
        else:
            return 'other'

    def process_directory(self, directory: str, output_csv: str) -> int:
        """
        Process all images in a directory.

        Args:
            directory: Path to directory with images
            output_csv: Path for CSV results

        Returns:
            Number of images processed
        """
        image_path = Path(directory)

        if not image_path.exists():
            logger.error(f"Directory not found: {directory}")
            return 0

        # Find all images
        image_files = list(image_path.rglob('*.jpg')) + \
                     list(image_path.rglob('*.jpeg')) + \
                     list(image_path.rglob('*.png'))

        logger.info(f"Found {len(image_files)} images to process")

        # Process images
        results = []

        for image_file in image_files:
            try:
                detection_result = self.detect_objects(str(image_file))

                # Classify image
                image_class = self.classify_image(detection_result)

                # Extract channel from path
                channel_name = image_file.parent.name

                result_record = {
                    'image_path': str(image_file),
                    'channel_name': channel_name,
                    'image_category': image_class,
                    'detection_count': detection_result['detection_count'],
                    'detected_objects': json.dumps(detection_result['detected_objects']),
                    'confidence_scores': json.dumps(
                        detection_result.get('confidence_scores', [])
                    ),
                    'avg_confidence': (
                        sum(detection_result.get('confidence_scores', [0])) /
                        max(len(detection_result.get('confidence_scores', [1])), 1)
                    ),
                    'detection_timestamp': detection_result.get('detection_timestamp', ''),
                }

                results.append(result_record)
                self.processed_images += 1

                if self.processed_images % 10 == 0:
                    logger.info(f"Processed {self.processed_images} images...")

            except Exception as e:
                logger.warning(f"Error processing {image_file}: {str(e)}")
                continue

        # Save results to CSV
        if results:
            self._save_results_csv(results, output_csv)
            logger.info(f"Saved {len(results)} detection results to {output_csv}")

        return len(results)

    def _save_results_csv(self, results: List[Dict[str, Any]], output_path: str) -> None:
        """
        Save detection results to CSV file.

        Args:
            results: List of detection result dictionaries
            output_path: Path for output CSV file
        """
        ensure_directory(Path(output_path).parent)

        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = [
                'image_path', 'channel_name', 'image_category',
                'detection_count', 'detected_objects', 'confidence_scores',
                'avg_confidence', 'detection_timestamp'
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            writer.writerows(results)

    def log_summary(self) -> None:
        """Log detection summary."""
        logger.info("=" * 60)
        logger.info("YOLO DETECTION SUMMARY")
        logger.info("=" * 60)
        logger.info(f"Images processed: {self.processed_images}")
        logger.info(f"Total detections: {self.detections_count}")
        logger.info(f"Average detections per image: {
            self.detections_count / max(self.processed_images, 1):.2f
        }")
        logger.info("=" * 60)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Run YOLO object detection on downloaded images'
    )
    parser.add_argument(
        '--input',
        type=str,
        default='data/raw/images',
        help='Directory containing downloaded images'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='data/processed/yolo_detections.csv',
        help='Output CSV file for detection results'
    )
    parser.add_argument(
        '--model',
        type=str,
        default='yolov8n',
        help='YOLO model size (n/s/m/l/x)'
    )
    parser.add_argument(
        '--confidence',
        type=float,
        default=0.5,
        help='Detection confidence threshold'
    )

    args = parser.parse_args()

    try:
        logger.info("Starting YOLO image detection...")

        detector = YOLODetector(model_name=args.model, confidence=args.confidence)

        # Process directory
        count = detector.process_directory(args.input, args.output)

        # Log summary
        detector.log_summary()

        logger.info("Image detection completed successfully")

    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        raise


if __name__ == '__main__':
    main()
