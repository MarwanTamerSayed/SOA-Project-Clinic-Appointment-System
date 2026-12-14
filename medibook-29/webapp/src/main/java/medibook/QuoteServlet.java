package medibook;

import java.io.IOException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * book.jsp - the booking summary and the price breakdown, shown before
 * the patient confirms. It calls:
 *   Billing  POST /api/billing/quote     the price
 *   Doctor   GET  /api/doctors/{id}      name, specialty, room
 *   Doctor   GET  /api/slots/{slot_id}   date and time
 */
@WebServlet(name = "QuoteServlet", urlPatterns = {"/quote"})
public class QuoteServlet extends HttpServlet 
{

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        if (request.getSession(false) == null || request.getSession(false).getAttribute("patient_id") == null) 
        {
            response.sendRedirect("login");
            return;
        }

        String doctorId = request.getParameter("doctor_id");
        String slotId = request.getParameter("slot_id");
        if (doctorId == null || !doctorId.matches("\\d+")
                || slotId == null || !slotId.matches("\\d+")) 
        {
            Web.showError(request, response, 400, "Please choose a slot first");
            return;
        }

        int patientId = ((Number) request.getSession(false).getAttribute("patient_id")).intValue();

        // 1. the price - Gson builds the JSON, never String.format
        JsonObject body = new JsonObject();
        body.addProperty("patient_id", patientId);
        body.addProperty("doctor_id", Integer.parseInt(doctorId));

        ApiClient.Reply quoteReply = ApiClient.post(Config.billingUrl("/api/billing/quote"), body.toString());
        if (quoteReply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (quoteReply.status != 200) 
        {
            Web.showError(request, response, quoteReply.status,
                    Web.serviceMessage(quoteReply.body));
            return;
        }
        JsonObject quote = JsonParser.parseString(quoteReply.body).getAsJsonObject();

        // 2. the doctor, for the summary
        ApiClient.Reply doctorReply = ApiClient.get(Config.doctorUrl("/api/doctors/" + doctorId));
        if (doctorReply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (doctorReply.status != 200) 
        {
            Web.showError(request, response, doctorReply.status,
                    Web.serviceMessage(doctorReply.body));
            return;
        }
        JsonObject doctor = JsonParser.parseString(doctorReply.body).getAsJsonObject();

        // 3. the slot - it must still be free
        ApiClient.Reply slotReply = ApiClient.get(Config.doctorUrl("/api/slots/" + slotId));
        if (slotReply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (slotReply.status != 200) 
        {
            Web.showError(request, response, slotReply.status,
                    Web.serviceMessage(slotReply.body));
            return;
        }
        JsonObject slot = JsonParser.parseString(slotReply.body).getAsJsonObject();
        if (!"AVAILABLE".equals(slot.get("status").getAsString())) 
        {
            Web.showError(request, response, 409, "This slot is already booked");
            return;
        }

        request.setAttribute("doctor", doctor);
        request.setAttribute("slot", slot);
        request.setAttribute("quote", quote);
        request.setAttribute("doctorId", doctorId);
        request.setAttribute("slotId", slotId);
        request.getRequestDispatcher("/book.jsp").forward(request, response);
    }
}
