package medibook;

import java.io.IOException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

/**
 * The Cancel button on my-appointments.jsp is posted here.
 * Calls the Appointment Service: PUT /api/appointments/{id}/cancel
 * (section 6.2: release the slot, cancel the invoice, notify the patient).
 * On 200 the patient lands back on my-appointments.jsp.
 */
@WebServlet(name = "CancelServlet", urlPatterns = {"/cancel"})
public class CancelServlet extends HttpServlet 
{

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
    {
        response.sendRedirect("my-appointments");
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

        String appointmentId = request.getParameter("appointment_id");
        if (appointmentId == null || !appointmentId.matches("\\d+")) 
        {
            Web.showError(request, response, 400, "Please choose an appointment first");
            return;
        }

        ApiClient.Reply reply = ApiClient.put(
                Config.appointmentUrl("/api/appointments/" + appointmentId + "/cancel"),
                null);

        if (reply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (reply.status != 200) 
        {
            Web.showError(request, response, reply.status, Web.serviceMessage(reply.body));
            return;
        }

        response.sendRedirect("my-appointments");
    }
}
