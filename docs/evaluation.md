# Evaluation notes

Automated tests exercise threshold boundaries, validation, persistence, filtering, reporting, reset and appeals using test doubles. These tests do not measure classifier accuracy.

A representative labeled evaluation dataset has not been supplied or evaluated. Precision, recall, F1, false-positive rates, false-negative rates and demographic performance remain unknown. Measure them on appropriately licensed, independently labeled examples with separate validation and test splits. Include benign educational discussion, quoted language, varied image contexts and representative video frames. Record model revisions, thresholds, hardware and latency.

Video sampling can miss brief events. OCR depends on text size, contrast and the installed Tesseract language data. Audio is not analyzed.

## Local text smoke test

The pinned text model ran on CPU against the five project-authored examples. The run produced 2 true positives, 3 true negatives, 0 false positives and 0 false negatives. Precision, recall and F1 were each 1.0 on this tiny fixture. Elapsed time was 8.68 seconds including initialization. These figures cannot be generalized to real users or content.

Real image inference also completed on a generated solid-color image. This checks execution only. It provides no evidence of classification accuracy.

A real generated two-second video also completed frame sampling, Tesseract OCR and both classifiers on CPU. This verifies the local processing path on one benign clip. It does not measure video or OCR accuracy.
