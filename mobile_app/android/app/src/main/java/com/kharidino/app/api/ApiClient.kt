package com.kharidino.app.api

import okhttp3.Cookie
import okhttp3.CookieJar
import okhttp3.HttpUrl
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory

private class AppCookieJar : CookieJar {
    private val cookies = mutableMapOf<String, List<Cookie>>()
    @Synchronized override fun saveFromResponse(url: HttpUrl, received: List<Cookie>) {
        val current = cookies[url.host].orEmpty().filterNot { old -> received.any { it.name == old.name } }
        cookies[url.host] = (current + received).filterNot { it.expiresAt < System.currentTimeMillis() }
    }
    @Synchronized override fun loadForRequest(url: HttpUrl): List<Cookie> =
        cookies[url.host].orEmpty().filter { it.expiresAt >= System.currentTimeMillis() && it.matches(url) }
}

object ApiClient {
    private val httpClient = OkHttpClient.Builder()
        .cookieJar(AppCookieJar())
        .addInterceptor { chain ->
            chain.proceed(chain.request().newBuilder()
                .header("Authorization", "Kharidino-Mobile")
                .build())
        }
        .build()

    val service: KharidinoApi by lazy {
        Retrofit.Builder()
            .baseUrl(KHARIDINO_BASE_URL)
            .client(httpClient)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(KharidinoApi::class.java)
    }
}
