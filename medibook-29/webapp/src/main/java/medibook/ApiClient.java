package medibook;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/**
 * Calls the Flask services with java.net.http.HttpClient.
 * A timeout or a refused connection does not throw: it returns a Reply
 * with failed = true, so a servlet can show a friendly message.
 */
public final class ApiClient 
{

    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();

    private ApiClient() 
    {
    }

    /** Answer of a service: an HTTP status and its JSON body. */
    public static final class Reply 
    {
        public final int status;
        public final String body;
        public final boolean failed;

        Reply(int status, String body, boolean failed) 
        {
            this.status = status;
            this.body = body;
            this.failed = failed;
        }
    }

    public static Reply get(String url) 
    {
        return send("GET", url, null);
    }

    public static Reply post(String url, String jsonBody)
    {
        return send("POST", url, jsonBody);
    }

    public static Reply put(String url, String jsonBody) 
    {
        return send("PUT", url, jsonBody);
    }

    private static Reply send(String method, String url, String jsonBody) 
    {
        try 
        {
            HttpRequest.Builder builder = HttpRequest.newBuilder(URI.create(url))
                    .timeout(Duration.ofSeconds(3))
                    .header("Content-Type", "application/json");
            if (jsonBody == null) 
            {
                builder.method(method, HttpRequest.BodyPublishers.noBody());
            }
            else 
            {
                builder.method(method, HttpRequest.BodyPublishers.ofString(jsonBody));
            }
            HttpResponse<String> response =
                    CLIENT.send(builder.build(), HttpResponse.BodyHandlers.ofString());
            return new Reply(response.statusCode(), response.body(), false);
        } 
        catch (IOException | InterruptedException e) 
        {
            if (e instanceof InterruptedException) 
            {
                Thread.currentThread().interrupt();
            }
            // Service is down or timed out
            return new Reply(-1, null, true);
        }
    }
}
