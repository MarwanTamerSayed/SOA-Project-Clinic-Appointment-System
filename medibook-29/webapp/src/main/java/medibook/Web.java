package medibook;

import java.io.IOException;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * Small helpers shared by every servlet:
 * a friendly error page instead of a Java stack trace.
 */
public final class Web 
{

    /** Shown when a service is down or timed out (connection refused). */
    public static final String UNAVAILABLE_MESSAGE =
            "This service is temporarily unavailable, please try again";

    private Web() 
    {
    }

    /** Send the user to error.jsp with the service's message. */
    public static void showError(HttpServletRequest request, HttpServletResponse response,
                                  int status, String message)
            throws ServletException, IOException 
            {
        request.setAttribute("status", status);
        request.setAttribute("message", message);
        response.setStatus(status);
        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }

    /** Show the "service is down" message. */
    public static void showUnavailable(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        showError(request, response, 503, UNAVAILABLE_MESSAGE);
    }

    /** Reads message out of {"error": {"code": ..., "message": ...}}. */
    public static String serviceMessage(String body) 
    {
        if (body == null || body.isEmpty()) 
        {
            return UNAVAILABLE_MESSAGE;
        }
        try 
        {
            JsonObject error = JsonParser.parseString(body).getAsJsonObject()
                    .getAsJsonObject("error");
            return error.get("message").getAsString();
        } 
        catch (RuntimeException e) 
        {
            return "The service answered with an unexpected error";
        }
    }
}
