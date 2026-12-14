package medibook;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/**
 * status.jsp - checks that the five services answer.
 * Calls every service's GET /health (ground rule 4).
 */
@WebServlet(name = "HealthServlet", urlPatterns = {"/status"})
public class HealthServlet extends HttpServlet 
{

    /** One line of the status table. status.jsp reads these fields. */
    public static final class ServiceStatus 
    {
        public final String name;
        public final String port;
        public final boolean up;

        ServiceStatus(String name, String port, boolean up) 
        {
            this.name = name;
            this.port = port;
            this.up = up;
        }
    }

    /** Display name and config key of each service. */
    private static final String[][] SERVICES = {
        {"Appointment", "appointment.service.url"},
        {"Doctor & Schedule", "doctor.service.url"},
        {"Billing", "billing.service.url"},
        {"Patient", "patient.service.url"},
        {"Notification", "notification.service.url"},
    };

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        if (request.getSession(false) == null || request.getSession(false).getAttribute("patient_id") == null) 
        {
            response.sendRedirect("login");
            return;
        }

        List<ServiceStatus> statuses = new ArrayList<ServiceStatus>();
        for (String[] service : SERVICES) 
        {
            String url = Config.get(service[1]);
            ApiClient.Reply reply = ApiClient.get(url + "/health");
            boolean up = !reply.failed && reply.status == 200;
            statuses.add(new ServiceStatus(service[0], portOf(url), up));
        }

        request.setAttribute("statuses", statuses);
        request.getRequestDispatcher("/status.jsp").forward(request, response);
    }

    /** The port of a base URL, for example http://127.0.0.1:5003 -> 5003. */
    private static String portOf(String url) 
    {
        int colon = url.lastIndexOf(':');
        if (colon < 0) 
        {
            return "";
        }
        String rest = url.substring(colon + 1);
        int slash = rest.indexOf('/');
        return slash < 0 ? rest : rest.substring(0, slash);
    }
}
