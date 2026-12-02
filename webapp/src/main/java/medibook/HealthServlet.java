package medibook;

import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * status.jsp - shows whether each of the five Flask services is running.
 * Calls GET /health on every service (ground rule 4).
 * A service that is down, times out, or answers badly is shown as DOWN;
 * the page itself never fails because one service is down.
 */
@WebServlet(name = "HealthServlet", urlPatterns = {"/status"})
public class HealthServlet extends HttpServlet {

    /** One row of the status table. */
    public static final class ServiceStatus {
        public final String name;
        public final String port;
        public final boolean up;

        ServiceStatus(String name, String port, boolean up) {
            this.name = name;
            this.port = port;
            this.up = up;
        }
    }

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        if (request.getSession(false) == null
                || request.getSession(false).getAttribute("patient_id") == null) {
            response.sendRedirect("login");
            return;
        }

        // Display name -> base URL (from config.properties, ground rule 6)
        Map<String, String> services = new LinkedHashMap<>();
        services.put("Appointment", Config.appointmentUrl(""));
        services.put("Doctor & Schedule", Config.doctorUrl(""));
        services.put("Billing", Config.billingUrl(""));
        services.put("Patient", Config.patientUrl(""));
        services.put("Notification", Config.notificationUrl(""));

        List<ServiceStatus> statuses = new ArrayList<>();
        for (Map.Entry<String, String> service : services.entrySet()) {
            String baseUrl = service.getValue();
            String port = baseUrl.substring(baseUrl.lastIndexOf(':') + 1);
            statuses.add(new ServiceStatus(service.getKey(), port, isUp(baseUrl)));
        }

        request.setAttribute("statuses", statuses);
        request.getRequestDispatcher("/status.jsp").forward(request, response);
    }

    /** True only if GET /health answers 200 with {"status": "UP"}. */
    private static boolean isUp(String baseUrl) {
        ApiClient.Reply reply = ApiClient.get(baseUrl + "/health");
        if (reply.failed || reply.status != 200) {
            return false;
        }
        try {
            JsonObject body = JsonParser.parseString(reply.body).getAsJsonObject();
            return "UP".equals(body.get("status").getAsString());
        } catch (RuntimeException e) {
            return false;
        }
    }
}
