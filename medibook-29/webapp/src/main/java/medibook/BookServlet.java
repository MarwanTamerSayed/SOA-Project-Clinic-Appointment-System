package medibook;

import java.io.IOException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * book.jsp is posted here. It calls the Appointment Service, which does
 * all eight booking steps:
 *   POST /api/appointments/book
 * On 201 the answer goes to confirmation.jsp.
 */
@WebServlet(name = "BookServlet", urlPatterns = {"/book"})
public class BookServlet extends HttpServlet 
{

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        response.sendRedirect("index");
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) 
        {
            response.sendRedirect("login");
            return;
        }
        int patientId = ((Number) session.getAttribute("patient_id")).intValue();

        String doctorId = request.getParameter("doctor_id");
        String slotId = request.getParameter("slot_id");
        String reason = request.getParameter("reason");
        if (doctorId == null || !doctorId.matches("\\d+")
                || slotId == null || !slotId.matches("\\d+")) 
        {
            Web.showError(request, response, 400, "Please choose a slot first");
            return;
        }
        if (reason == null || reason.trim().isEmpty()) 
        {
            Web.showError(request, response, 400, "Please tell us the reason for the visit");
            return;
        }

        // Gson builds the JSON, never String concatenation (ground rule 2)
        JsonObject body = new JsonObject();
        body.addProperty("patient_id", patientId);
        body.addProperty("doctor_id", Integer.parseInt(doctorId));
        body.addProperty("slot_id", Integer.parseInt(slotId));
        body.addProperty("reason", reason.trim());

        ApiClient.Reply reply = ApiClient.post(
                Config.appointmentUrl("/api/appointments/book"), body.toString());

        if (reply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (reply.status != 201) 
        {
            Web.showError(request, response, reply.status, Web.serviceMessage(reply.body));
            return;
        }

        JsonObject booking = JsonParser.parseString(reply.body).getAsJsonObject();
        request.setAttribute("booking", booking);
        request.getRequestDispatcher("/confirmation.jsp").forward(request, response);
    }
}
