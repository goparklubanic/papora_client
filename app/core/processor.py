from app.services.csv_service import count_csv_data_rows, iter_csv_batches
from app.services.transform_service import build_payload


def process_csv(file_path, api_service, batch_size, progress_callback,
                status_callback, cancel_check):
    total_rows = count_csv_data_rows(file_path)
    processed_rows = 0
    successful_batches = 0
    failed_batches = 0
    total_batches = (total_rows + batch_size - 1) // batch_size

    # Laravel requires a CSRF token for the upload; obtain it once up front.
    status_callback("Requesting CSRF token...")
    api_service.fetch_csrf_token()
    status_callback("CSRF token acquired.")

    for batch_number, frame in enumerate(
        iter_csv_batches(file_path, batch_size), start=1
    ):
        if cancel_check():
            break

        row_count = len(frame)
        status_callback(f"Preparing batch {batch_number}/{total_batches}")

        try:
            payload = build_payload(frame)
            api_service.send_batch(payload)
            successful_batches += 1
            processed_rows += row_count
            status_callback(
                f"Batch {batch_number}/{total_batches}: sent {row_count} row(s)"
            )
        except Exception as exc:
            failed_batches += 1
            processed_rows += row_count
            status_callback(
                f"Batch {batch_number}/{total_batches}: FAILED - {exc}"
            )

        progress_callback(processed_rows, total_rows)

    return {
        "total_rows": total_rows,
        "processed_rows": processed_rows,
        "successful_batches": successful_batches,
        "failed_batches": failed_batches,
        "cancelled": cancel_check(),
    }
