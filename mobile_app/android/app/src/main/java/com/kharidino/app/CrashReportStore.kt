package com.kharidino.app

import android.content.Context
import android.app.AlertDialog
import android.widget.ScrollView
import android.widget.TextView
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Small on-device crash/error journal. Kept locally; never uploads logs.
 */
object CrashReportStore {
    private const val FILE_NAME = "kharidino_diagnostics.log"
    private const val MAX_CHARS = 120_000
    @Volatile private var previousHandler: Thread.UncaughtExceptionHandler? = null

    private fun file(context: Context) = File(context.filesDir, FILE_NAME)

    @Synchronized
    fun record(context: Context, category: String, message: String, throwable: Throwable? = null) {
        try {
            val stamp = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US).format(Date())
            val detail = buildString {
                append("\n[").append(stamp).append("] ").append(category).append("\n")
                append(message).append("\n")
                throwable?.let {
                    append(it.javaClass.name).append(": ").append(it.localizedMessage ?: "").append("\n")
                    append(it.stackTraceToString())
                }
                append("\n----------------------------------------\n")
            }
            val target = file(context)
            target.parentFile?.mkdirs()
            target.appendText(detail)
            if (target.length() > MAX_CHARS) {
                val tail = target.readText().takeLast(MAX_CHARS)
                target.writeText(tail)
            }
        } catch (_: Exception) {
            // Diagnostics must never cause another application failure.
        }
    }

    fun read(context: Context): String = try {
        val target = file(context)
        if (target.exists()) target.readText().takeLast(MAX_CHARS) else "هنوز خطایی ثبت نشده است."
    } catch (e: Exception) {
        "خواندن گزارش‌ها ممکن نشد: ${e.localizedMessage}"
    }

    fun install(context: Context) {
        if (previousHandler != null) return
        previousHandler = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { thread, error ->
            record(context, "CRASH / Uncaught exception", "Thread: ${thread.name}", error)
            previousHandler?.uncaughtException(thread, error)
        }
    }

    fun show(context: Context) {
        val body = TextView(context).apply {
            text = read(context)
            textSize = 12f
            setTextIsSelectable(true)
            setPadding(24, 16, 24, 16)
        }
        val scroll = ScrollView(context).apply { addView(body) }
        AlertDialog.Builder(context)
            .setTitle("مرکز سلامت و گزارش خطا")
            .setMessage("گزارش‌ها فقط روی همین دستگاه ذخیره می‌شوند. برای پشتیبانی می‌توانی متن را کپی کنی.")
            .setView(scroll)
            .setPositiveButton("بستن", null)
            .setNeutralButton("اشتراک‌گذاری گزارش") { _, _ ->
                val send = android.content.Intent(android.content.Intent.ACTION_SEND).apply {
                    type = "text/plain"
                    putExtra(android.content.Intent.EXTRA_SUBJECT, "گزارش خطای خریدینو")
                    putExtra(android.content.Intent.EXTRA_TEXT, read(context))
                }
                context.startActivity(android.content.Intent.createChooser(send, "ارسال گزارش"))
            }
            .show()
    }
}
